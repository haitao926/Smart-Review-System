<template>
  <div v-if="isLoading" class="fixed inset-0 z-[60] modal-mask flex items-center justify-center p-8 fade-in">
    <div class="bg-white rounded-2xl shadow-2xl w-full max-w-lg flex flex-col overflow-hidden relative p-8 text-center">
        
        <div class="w-16 h-16 border-4 border-blue-100 border-t-blue-600 rounded-full animate-spin mb-6 mx-auto"></div>
        
        <h3 class="font-bold text-slate-800 text-xl mb-2">AI 智能评审进行中</h3>
        <p class="text-slate-500 text-sm mb-6 min-h-[1.5em]">{{ progressState.message || '正在初始化...' }}</p>
        
        <!-- Progress Bar -->
        <div class="w-full bg-slate-100 rounded-full h-3 mb-2 overflow-hidden relative">
            <div class="bg-blue-600 h-full transition-all duration-300 ease-out" 
                 :style="{width: percentage + '%'}">
                 <!-- Shimmer effect -->
                 <div class="absolute inset-0 bg-white/30 w-full h-full animate-shimmer"></div>
            </div>
        </div>
        
        <div class="flex justify-between text-xs font-bold text-slate-400 font-mono">
            <span>{{ phaseText }}</span>
            <span>{{ percentage }}%</span>
        </div>
        
        <div class="mt-8 p-4 bg-slate-50 rounded-lg text-xs text-left text-slate-500 space-y-1">
            <p><i class="fas fa-info-circle mr-1"></i> 第一阶段：建立文件索引与评分细则映射</p>
            <p><i class="fas fa-info-circle mr-1"></i> 第二阶段：多模态推理与逐项评分</p>
        </div>

    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useReviewData } from '../composables/useReviewData'

const { isLoading, progressState } = useReviewData()

const percentage = computed(() => {
    const { current, total, stage } = progressState.value
    if (stage === 'completed') return 100
    if (stage === 'error') return 100
    if (stage === 'scanning') return 2
    if (stage === 'saving') return 98
    
    if (stage === 'phase1') {
        // Phase 1 (Indexing): 2% -> 20%
        const p = total > 0 ? (current / total) : 0
        return 2 + Math.floor(p * 18)
    }
    
    if (stage === 'phase2') {
        // Phase 2 (Scoring): 20% -> 95%
        const p = total > 0 ? (current / total) : 0
        return 20 + Math.floor(p * 75)
    }
    
    return 0
})

const phaseText = computed(() => {
    const { stage, current, total } = progressState.value
    if (stage === 'phase1') return `索引阶段 (${current}/${total})`
    if (stage === 'phase2') return `评分阶段 (${current}/${total})`
    return stage.toUpperCase()
})
</script>

<style scoped>
.modal-mask { background: rgba(15, 23, 42, 0.9); backdrop-filter: blur-sm; }
.fade-in { animation: fadeIn 0.3s ease-out; }
@keyframes fadeIn { from { opacity: 0; transform: scale(0.95); } to { opacity: 1; transform: scale(1); } }
@keyframes shimmer { from { transform: translateX(-100%); } to { transform: translateX(100%); } }
.animate-shimmer { animation: shimmer 2s infinite linear; }
</style>