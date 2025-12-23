<template>
  <aside class="w-[360px] flex-shrink-0 bg-white border-l border-slate-200 z-20 shadow-[-4px_0_15px_-3px_rgba(0,0,0,0.03)] flex flex-col h-full">
    <div class="h-16 border-b border-slate-100 flex items-center px-6 bg-white shrink-0 justify-between">
        <h3 class="font-bold text-slate-800 text-sm flex items-center gap-2"><i class="fas fa-pen-to-square text-emerald-600"></i> 人工复核台</h3>
        <div class="flex items-center gap-3 text-[11px] text-slate-400">
            <div class="flex items-center gap-2">
                <i class="fas fa-file-alt"></i>
                <span class="truncate max-w-[120px]" :title="criteriaLabel">{{ criteriaLabel }}</span>
                <button class="text-blue-500 hover:text-blue-700" @click="triggerCriteriaUpload" title="上传评分标准 (txt/excel)"><i class="fas fa-upload"></i></button>
                <a href="/api/criteria/template" target="_blank" class="text-emerald-500 hover:text-emerald-700" title="下载Excel模板"><i class="fas fa-download"></i></a>
                <input ref="criteriaInput" type="file" class="hidden" accept=".txt,.xlsx,.xls" @change="handleCriteriaSelect">
            </div>
            <button class="text-indigo-500 hover:text-indigo-700 flex items-center gap-1" @click="showSettingsModal = true" title="任务设置">
                <i class="fas fa-sliders-h"></i><span class="hidden sm:inline">设置</span>
            </button>
        </div>
    </div>

    <div v-if="selectedItem" class="flex-1 overflow-y-auto p-6 space-y-8">
        <!-- Score -->
        <div class="bg-slate-50 rounded-2xl p-6 border border-slate-100 text-center">
            <label class="block text-xs font-bold text-slate-400 uppercase mb-4 tracking-widest">最终得分</label>
            <div class="flex items-center justify-center gap-1 mb-6">
                <button @click="selectedItem.score_actual = Math.max(0, selectedItem.score_actual-1)" class="w-8 h-8 rounded-full bg-white border border-slate-200 text-slate-400 hover:text-blue-600 hover:border-blue-600 transition"><i class="fas fa-minus"></i></button>
                <input type="number" v-model="selectedItem.score_actual" :max="selectedItem.score_max" min="0" class="text-5xl font-bold text-slate-800 bg-transparent text-center w-24 border-none focus:outline-none">
                <button @click="selectedItem.score_actual = Math.min(selectedItem.score_max, selectedItem.score_actual+1)" class="w-8 h-8 rounded-full bg-white border border-slate-200 text-slate-400 hover:text-blue-600 hover:border-blue-600 transition"><i class="fas fa-plus"></i></button>
            </div>
            <div class="text-xs font-medium text-slate-400 bg-white inline-block px-3 py-1 rounded-full border border-slate-100 shadow-sm">上限：{{ selectedItem.score_max }} 分</div>
        </div>

        <!-- Status -->
        <div>
            <label class="block text-xs font-bold text-slate-400 uppercase mb-3 tracking-widest">判定结论</label>
            <div class="space-y-2">
                <button v-for="opt in statusOptions" :key="opt.val" 
                        @click="selectedItem.status = opt.val"
                        class="w-full flex items-center gap-4 p-3.5 rounded-xl border text-left transition-all duration-200 relative overflow-hidden group"
                        :class="selectedItem.status === opt.val ? opt.activeClass + ' shadow-sm' : 'border-slate-100 bg-slate-50/50 hover:bg-white hover:border-slate-300'">
                    <div class="w-5 h-5 rounded-full border-2 flex items-center justify-center shrink-0 transition-colors"
                         :class="selectedItem.status === opt.val ? opt.dotClass : 'border-slate-300 group-hover:border-slate-400'">
                         <div v-if="selectedItem.status === opt.val" class="w-2.5 h-2.5 rounded-full bg-current"></div>
                    </div>
                    <span class="text-sm font-bold" :class="selectedItem.status === opt.val ? 'text-slate-800' : 'text-slate-500'">{{ opt.label }}</span>
                </button>
            </div>
        </div>

        <!-- Comments -->
        <div>
            <label class="block text-xs font-bold text-slate-400 uppercase mb-2 tracking-widest">备注说明</label>
            <textarea v-model="selectedItem.comments" rows="6" class="w-full bg-slate-50 border border-slate-200 rounded-xl p-4 text-sm focus:ring-2 focus:ring-blue-500 focus:bg-white focus:border-transparent outline-none resize-none placeholder-slate-400 transition" placeholder="在此记录扣分原因或补充说明..."></textarea>
        </div>
    </div>
    
    <div v-else class="flex-1 flex flex-col items-center justify-center p-8 text-center text-slate-300">
        <i class="fas fa-arrow-left text-2xl mb-2"></i>
        <p class="text-xs">请选择左侧条目</p>
    </div>

    <!-- Actions -->
    <div class="p-5 border-t border-slate-200 bg-white space-y-3 shrink-0">
        <button v-if="!isSingleMode" @click="showBatchModal = true" class="w-full bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700 text-white py-3.5 rounded-xl text-sm font-bold transition shadow-lg shadow-blue-200 hover:shadow-xl flex items-center justify-center gap-2 active:scale-95 duration-150">
            <i class="fas fa-layer-group"></i> 批量项目评审 (ZIP)
        </button>
        <button @click="saveData" class="w-full bg-slate-900 hover:bg-black text-white py-3.5 rounded-xl text-sm font-bold transition shadow-lg shadow-slate-200 hover:shadow-xl flex items-center justify-center gap-2 active:scale-95 duration-150">
            <i class="fas fa-save"></i> 保存本次评审
        </button>
        <button @click="exportExcel" class="w-full bg-emerald-600 hover:bg-emerald-700 text-white py-3.5 rounded-xl text-sm font-bold transition shadow-lg shadow-emerald-200 hover:shadow-xl flex items-center justify-center gap-2 active:scale-95 duration-150">
            <i class="fas fa-file-excel"></i> 导出成绩报表
        </button>
        <button v-if="selectedItem" @click="triggerAI(false, [selectedItem.id])" class="w-full bg-blue-50 border border-blue-200 text-blue-600 py-3.5 rounded-xl text-sm font-bold hover:bg-blue-100 transition flex items-center justify-center gap-2">
            <i class="fas fa-robot"></i> AI 重评此项
        </button>
        <button @click="triggerAI(false, null)" class="w-full bg-white border border-slate-200 text-slate-600 py-3.5 rounded-xl text-sm font-bold hover:bg-slate-50 hover:text-slate-800 transition flex items-center justify-center gap-2">
            <i class="fas fa-sync-alt"></i> 重跑全部 AI
        </button>
    </div>
  </aside>
</template>

<script setup>
import { useReviewData } from '../composables/useReviewData'
import { computed, onMounted, ref } from 'vue'

const props = defineProps({
    isSingleMode: { type: Boolean, default: false }
})

const { selectedItem, saveData, triggerAI, exportExcel, showBatchModal, criteriaInfo, fetchCriteriaInfo, uploadCriteria, showSettingsModal } = useReviewData()

const criteriaInput = ref(null)
const criteriaLabel = computed(() => {
    if (!criteriaInfo.value || !criteriaInfo.value.active_file) return '未加载评分标准'
    return criteriaInfo.value.active_file.split(/[\\/]/).pop()
})

const triggerCriteriaUpload = () => criteriaInput.value?.click()
const handleCriteriaSelect = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    await uploadCriteria(file)
    e.target.value = ''
}

onMounted(() => {
    fetchCriteriaInfo()
})

const statusOptions = [
    {val: 'ok', label: '符合要求', activeClass: 'bg-green-50 border-green-500', dotClass: 'text-green-600 border-green-600'},
    {val: 'warning', label: '存疑 / 需补充', activeClass: 'bg-amber-50 border-amber-500', dotClass: 'text-amber-600 border-amber-600'},
    {val: 'missing', label: '缺失 / 不符合', activeClass: 'bg-red-50 border-red-500', dotClass: 'text-red-600 border-red-600'}
]
</script>
