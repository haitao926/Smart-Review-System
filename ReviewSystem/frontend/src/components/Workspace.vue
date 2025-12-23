<template>
  <main class="flex-1 bg-slate-50 flex flex-col min-w-0 relative h-full overflow-hidden">
    <div v-if="selectedItem" class="h-full flex flex-col">
        <!-- Header -->
        <header class="h-16 bg-white border-b border-slate-200 px-8 flex items-center justify-between shrink-0 shadow-sm z-10">
            <div class="flex flex-col justify-center min-w-0">
                <div class="flex items-center gap-2 text-xs text-slate-500 mb-0.5 font-medium">
                    <span class="bg-slate-100 text-slate-600 px-1.5 py-0.5 rounded border border-slate-200 flex-shrink-0">{{ selectedItem.id }}</span>
                    <span class="truncate">{{ selectedItem.dimension }}</span>
                </div>
                <h1 class="text-lg font-bold text-slate-800 tracking-tight truncate">{{ selectedItem.name }}</h1>
            </div>
            <div class="flex items-center gap-3 flex-shrink-0">
                <span class="px-3 py-1.5 rounded-full text-xs font-bold uppercase tracking-wide flex items-center gap-2 shadow-sm border border-transparent"
                      :class="statusBadge.bg + ' ' + statusBadge.text">
                    <i class="fas fa-circle text-[6px]"></i>
                    {{ statusBadge.label }}
                </span>
            </div>
        </header>

        <!-- Content -->
        <div class="flex-1 overflow-y-auto p-8 space-y-8">
            
            <!-- 评分标准 -->
            <div class="bg-white rounded-xl border border-slate-200 shadow-sm p-6 relative overflow-hidden">
                <div class="absolute top-0 left-0 w-1 h-full bg-slate-300"></div>
                <h3 class="font-bold text-slate-800 text-sm mb-3 flex items-center gap-2"><i class="fas fa-book-open text-slate-400"></i> 评分标准细则</h3>
                <div class="text-slate-600 text-sm leading-7 text-justify bg-slate-50 p-4 rounded-lg border border-slate-100 whitespace-pre-line">
                    {{ selectedItem.criteria_desc || "（暂无详细评分描述）" }}
                    <div class="mt-2 text-xs text-slate-400 font-medium text-right">满分：{{ selectedItem.score_max }} 分</div>
                </div>
            </div>

            <!-- AI 意见 -->
            <div class="bg-white rounded-xl border border-indigo-100 shadow-sm overflow-hidden ring-1 ring-indigo-50">
                <div class="bg-indigo-50/60 px-6 py-3 border-b border-indigo-100 flex justify-between items-center">
                    <h3 class="font-bold text-indigo-900 text-sm flex items-center gap-2"><i class="fas fa-robot text-indigo-500"></i> 智能评审意见</h3>
                </div>
                <div class="p-6">
                    <p v-if="selectedItem.evidence" class="text-slate-700 text-sm leading-8 tracking-wide text-justify whitespace-pre-wrap">{{ selectedItem.evidence }}</p>
                    <div v-else class="text-center py-6">
                        <p class="text-slate-400 text-sm italic mb-3">AI 暂未提取到关键证据</p>
                        <button @click="triggerAI" class="px-4 py-2 bg-white border border-indigo-200 text-indigo-600 rounded-lg text-xs font-medium hover:bg-indigo-50 transition shadow-sm">
                            运行单项 AI 分析
                        </button>
                    </div>
                </div>
            </div>

            <!-- 文件列表 -->
            <div>
                <div class="flex justify-between items-end mb-4 px-1">
                    <h3 class="font-bold text-slate-700 text-sm flex items-center gap-2"><i class="fas fa-folder-open text-amber-500"></i> 佐证材料 ({{ selectedItem.files ? selectedItem.files.length : 0 }})</h3>
                </div>
                <div v-if="selectedItem.files && selectedItem.files.length" class="grid grid-cols-1 xl:grid-cols-2 gap-4">
                    <div v-for="file in selectedItem.files" :key="file" 
                         @click="openPreview(file)"
                         class="bg-white border border-slate-200 hover:border-blue-400 hover:shadow-md rounded-xl p-4 cursor-pointer transition flex items-start gap-4 group">
                        <div class="w-12 h-12 rounded-lg bg-slate-50 flex items-center justify-center shrink-0 text-2xl group-hover:bg-blue-50 transition">
                            <i :class="getFileIcon(file)"></i>
                        </div>
                        <div class="min-w-0 flex-1 pt-1">
                            <div class="text-sm font-bold text-slate-700 truncate group-hover:text-blue-700 mb-1">{{ getFileName(file) }}</div>
                            <div class="text-xs text-slate-400 flex items-center gap-2">
                                <span>点击预览</span>
                            </div>
                        </div>
                    </div>
                </div>
                <div v-else class="border-2 border-dashed border-slate-200 rounded-xl py-12 text-center bg-white">
                    <i class="fas fa-inbox text-slate-300 text-4xl mb-3"></i>
                    <p class="text-slate-500 text-sm font-medium">暂无关联文件</p>
                </div>
            </div>
        </div>
    </div>
    
    <div v-else class="h-full flex flex-col items-center justify-center text-slate-400 bg-slate-50/50">
        <div class="w-24 h-24 bg-white rounded-full flex items-center justify-center mb-6 shadow-sm border border-slate-100">
            <i class="fas fa-hand-pointer text-4xl text-slate-200 animate-pulse"></i>
        </div>
        <p class="text-base font-medium text-slate-500">请从左侧大纲选择一项进行评审</p>
    </div>
  </main>
</template>

<script setup>
import { computed } from 'vue'
import { useReviewData } from '../composables/useReviewData'

const { selectedItem, openPreview, triggerAI } = useReviewData()

const statusBadge = computed(() => {
    const s = selectedItem.value?.status || 'pending'
    const map = {
        ok: {bg:'bg-green-100', text:'text-green-700', label:'符合'},
        warning: {bg:'bg-amber-100', text:'text-amber-700', label:'存疑'},
        missing: {bg:'bg-red-100', text:'text-red-700', label:'缺失'},
        pending: {bg:'bg-slate-100', text:'text-slate-500', label:'待评'}
    }
    return map[s]
})

const getFileName = (p) => p.split(/[\/]/).pop()
const getFileIcon = (p) => {
    const ext = p.split('.').pop().toLowerCase()
    if(['jpg','png','jpeg'].includes(ext)) return 'fas fa-image text-purple-500'
    if(ext === 'pdf') return 'fas fa-file-pdf text-red-500'
    return 'fas fa-file text-slate-400'
}
</script>
