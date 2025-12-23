<template>
  <aside class="w-[340px] flex-shrink-0 bg-white border-r border-slate-200 flex flex-col z-20 shadow-sm h-full">
    <!-- Header -->
    <div class="h-16 flex items-center justify-between px-5 border-b border-slate-100 shrink-0">
        <div class="font-bold text-slate-800 flex items-center gap-2 text-base">
            <div class="w-8 h-8 rounded-lg bg-blue-600 text-white flex items-center justify-center text-sm shadow-sm shadow-blue-200"><i class="fas fa-list-check"></i></div>
            <span class="whitespace-nowrap">评审标准大纲</span>
        </div>
        <div class="flex items-center gap-2">
            <button v-if="checkedItems.length > 0" @click="runBatchAI" class="text-xs bg-indigo-50 text-indigo-600 border border-indigo-200 px-2 py-1 rounded hover:bg-indigo-100 transition font-bold" title="批量 AI 评审">
                <i class="fas fa-play"></i> 评 {{ checkedItems.length }} 项
            </button>
            <button @click="showUploadModal = true" class="text-slate-400 hover:text-blue-600 transition" title="上传补充材料">
                <i class="fas fa-cloud-upload-alt text-lg"></i>
            </button>
        </div>
    </div>

    <!-- Search -->
    <div class="px-5 py-3 border-b border-slate-100 bg-white shrink-0">
        <div class="relative">
            <i class="fas fa-search absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 text-xs"></i>
            <input v-model="searchQuery" type="text" placeholder="搜索评分细则..." 
                   class="w-full bg-slate-50 border border-slate-200 rounded-lg pl-9 pr-3 py-2 text-xs font-medium text-slate-600 focus:outline-none focus:bg-white focus:border-blue-400 focus:ring-2 focus:ring-blue-50 transition placeholder-slate-400">
        </div>
    </div>

    <!-- List -->
    <div class="flex-1 overflow-y-auto pb-10 bg-white">
        <div v-for="(group, dimName) in displayGroups" :key="dimName">
            <div class="sticky top-0 z-10 bg-slate-50 border-y border-slate-100 px-5 py-3 flex justify-between items-center cursor-pointer group hover:bg-slate-100 transition shadow-sm" @click="toggleGroup(dimName)">
                <span class="text-[15px] font-bold text-slate-800 w-full break-words pr-2 leading-tight">
                    {{ formatDimName(dimName) }}
                </span>
                <i class="fas fa-chevron-down text-xs text-slate-400 transition-transform flex-shrink-0" :class="{'rotate-180': collapsed[dimName]}"></i>
            </div>
            
            <div v-show="!collapsed[dimName]" class="py-1">
                <div v-for="item in group" :key="item.id" 
                     class="group px-4 py-3 cursor-pointer border-l-4 border-transparent transition-colors hover:bg-slate-50 flex items-start gap-2"
                     :class="{'bg-blue-50 border-l-blue-600': selectedItem && selectedItem.id === item.id}"
                     @click="selectedItem = item">
                    
                    <!-- Checkbox -->
                    <div class="pt-1.5" @click.stop>
                        <input type="checkbox" :value="item.id" v-model="checkedItems" 
                               class="w-4 h-4 rounded border-slate-300 text-blue-600 focus:ring-blue-500 cursor-pointer">
                    </div>

                    <div class="flex items-start gap-3 w-full pl-1">
                        <span class="w-2 h-2 rounded-full mt-1.5 flex-shrink-0" :class="getStatusClass(item.status)"></span>
                        <div class="flex-1 min-w-0">
                            <div class="text-sm font-medium leading-relaxed mb-1.5 w-full whitespace-normal break-words"
                                 :class="selectedItem && selectedItem.id === item.id ? 'text-blue-700 font-bold' : 'text-slate-600 group-hover:text-slate-900'">
                                {{ item.name }}
                            </div>
                            <div class="flex items-center justify-between">
                                <span class="text-[10px] text-slate-400 font-mono bg-slate-50 px-1.5 rounded">{{ item.id }}</span>
                                <div class="text-[11px] font-bold font-mono" :class="item.score_actual > 0 ? 'text-blue-600' : 'text-slate-300'">
                                    {{ item.score_actual }} / {{ item.score_max }}
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
        
        <div v-if="Object.keys(displayGroups).length === 0" class="p-8 text-center text-slate-400 text-sm">
            没有找到匹配项
        </div>
    </div>

    <!-- Footer -->
    <div class="p-5 border-t border-slate-100 bg-slate-50 shrink-0">
        <button @click="showUploadModal = true" class="w-full mb-4 bg-white border border-slate-300 hover:border-blue-400 hover:text-blue-600 text-slate-600 py-2 rounded-lg text-sm font-medium transition flex items-center justify-center gap-2 shadow-sm">
            <i class="fas fa-plus-circle"></i> 上传补充材料包
        </button>
        <div class="flex justify-between items-end mb-2">
            <span class="text-xs text-slate-500 font-bold uppercase tracking-wider">当前总分</span>
            <span class="text-3xl font-bold text-slate-800 leading-none font-mono">{{ totalScore }}<span class="text-sm text-slate-400 font-normal ml-1">/ 100</span></span>
        </div>
        <div class="w-full bg-slate-200 h-2 rounded-full overflow-hidden">
            <div class="bg-blue-600 h-full transition-all duration-700 ease-out" :style="{width: totalScore + '%'}"></div>
        </div>
    </div>
  </aside>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { useReviewData } from '../composables/useReviewData'

const { groupedItems, selectedItem, totalScore, showUploadModal, triggerAI } = useReviewData()
const collapsed = ref({})
const searchQuery = ref('')
const checkedItems = ref([])

const displayGroups = computed(() => {
    if (!searchQuery.value) return groupedItems.value
    
    const q = searchQuery.value.toLowerCase()
    const filtered = {}
    
    Object.entries(groupedItems.value).forEach(([dim, items]) => {
        const matches = items.filter(i => 
            (i.name && i.name.toLowerCase().includes(q)) || 
            (i.id && i.id.toLowerCase().includes(q)) ||
            (i.criteria_desc && i.criteria_desc.toLowerCase().includes(q))
        )
        if (matches.length) filtered[dim] = matches
    })
    return filtered
})

watch(searchQuery, (newVal) => {
    if (newVal) {
        // Expand all groups when searching
        Object.keys(groupedItems.value).forEach(k => collapsed.value[k] = false)
    }
})

const runBatchAI = async () => {
    if (checkedItems.value.length === 0) return
    await triggerAI(false, checkedItems.value)
    // Clear selection after start? Or keep it?
    // User might want to see what they selected. 
    // But since it's async, maybe clear it? 
    // Let's keep it for now.
}

const toggleGroup = (dim) => collapsed.value[dim] = !collapsed.value[dim]
const formatDimName = (n) => n.split('（')[0]
const getStatusClass = (s) => {
    if(s==='ok') return 'bg-green-500'
    if(s==='warning') return 'bg-amber-500'
    if(s==='missing') return 'bg-red-500'
    return 'bg-slate-300'
}
</script>
