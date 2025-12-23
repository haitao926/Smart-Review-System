<template>
  <div class="h-screen w-screen flex items-center justify-center bg-slate-50 relative overflow-hidden">
    <!-- Background Decor -->
    <div class="absolute -top-20 -left-20 w-96 h-96 bg-blue-100 rounded-full blur-3xl opacity-50"></div>
    <div class="absolute bottom-0 right-0 w-[500px] h-[500px] bg-indigo-100 rounded-full blur-3xl opacity-50"></div>

    <div class="w-full max-w-7xl z-10 flex flex-col gap-8 p-6 h-full max-h-[90vh]">
        
        <!-- Header -->
        <div class="text-center shrink-0">
            <h1 class="text-4xl font-extrabold text-slate-800 tracking-tight mb-2">
                <span class="text-transparent bg-clip-text bg-gradient-to-r from-blue-600 to-indigo-600">智能评审</span>
                驾驶舱
            </h1>
            <p class="text-slate-500 text-lg">基于大语言模型的多模态自动化评审系统</p>
        </div>

        <div class="flex-1 grid grid-cols-1 lg:grid-cols-3 gap-6 min-h-0">
            
            <!-- Left: Config Section (Span 2) -->
            <div class="lg:col-span-2 bg-white rounded-2xl shadow-xl shadow-slate-200/50 border border-slate-100 flex flex-col overflow-hidden">
                <!-- Tabs -->
                <div class="flex border-b border-slate-100">
                    <button @click="activeTab = 'task'" 
                            class="flex-1 py-4 text-sm font-bold transition-colors flex items-center justify-center gap-2 relative"
                            :class="activeTab === 'task' ? 'text-blue-600 bg-blue-50/50' : 'text-slate-500 hover:text-slate-700 hover:bg-slate-50'">
                        <i class="fas fa-sliders-h"></i> 评审任务配置
                        <div v-if="activeTab === 'task'" class="absolute bottom-0 left-0 w-full h-0.5 bg-blue-600"></div>
                    </button>
                    <button @click="activeTab = 'model'" 
                            class="flex-1 py-4 text-sm font-bold transition-colors flex items-center justify-center gap-2 relative"
                            :class="activeTab === 'model' ? 'text-blue-600 bg-blue-50/50' : 'text-slate-500 hover:text-slate-700 hover:bg-slate-50'">
                        <i class="fas fa-cog"></i> 模型配置
                        <div v-if="activeTab === 'model'" class="absolute bottom-0 left-0 w-full h-0.5 bg-blue-600"></div>
                    </button>
                </div>

                <!-- Config Content -->
                <div class="flex-1 overflow-y-auto p-6">
                    
                    <!-- Task Config Tab -->
                    <div v-if="activeTab === 'task'" class="space-y-5">
                        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <div>
                                <label class="block text-xs font-bold text-slate-400 mb-1.5 ml-1">任务名称</label>
                                <input v-model="taskConfig.task_name" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-4 py-2.5 text-sm focus:ring-2 focus:ring-blue-200 focus:border-transparent transition" placeholder="例如：XX赛事评审">
                            </div>
                            <div>
                                <label class="block text-xs font-bold text-slate-400 mb-1.5 ml-1">任务目标</label>
                                <input v-model="taskConfig.task_intro" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-4 py-2.5 text-sm focus:ring-2 focus:ring-blue-200 focus:border-transparent transition" placeholder="简述评审背景与目标">
                            </div>
                        </div>

                        <div class="space-y-1">
                            <div class="flex items-center justify-between">
                                <label class="block text-xs font-bold text-slate-400 ml-1">评分标准 (Criteria)</label>
                                <div class="flex items-center gap-3">
                                    <a href="/api/criteria/template" target="_blank" class="text-xs text-emerald-600 hover:text-emerald-700 hover:underline flex items-center gap-1">
                                        <i class="fas fa-download"></i> 下载Excel模板
                                    </a>
                                    <button class="text-xs text-blue-600 hover:underline flex items-center gap-1" @click="criteriaInput.click()">
                                        <i class="fas fa-upload"></i> 上传文件
                                    </button>
                                </div>
                                <input ref="criteriaInput" type="file" class="hidden" accept=".txt,.xlsx,.xls" @change="handleCriteriaUpload">
                            </div>
                            <div class="w-full bg-slate-50 border border-slate-200 rounded-xl px-4 py-3 text-sm text-slate-700 flex items-center justify-between">
                                <span class="truncate">
                                    <i class="fas fa-file-alt text-slate-400 mr-2"></i>
                                    {{ criteriaName || '未加载评分标准' }}
                                </span>
                                <span v-if="criteriaInfo?.active_mtime" class="text-xs text-slate-400">
                                    {{ new Date(criteriaInfo.active_mtime * 1000).toLocaleString() }}
                                </span>
                            </div>
                        </div>

                        <div class="space-y-1">
                            <div class="flex items-center justify-between">
                                <label class="block text-xs font-bold text-slate-400 ml-1">评审要求 (Requirements)</label>
                                <div class="flex items-center gap-3">
                                    <a href="/api/requirements/template" target="_blank" class="text-xs text-slate-500 hover:text-slate-700 hover:underline flex items-center gap-1">
                                        <i class="fas fa-download"></i> 下载模板
                                    </a>
                                    <button class="text-xs text-blue-600 hover:underline flex items-center gap-1" @click="requirementsInput.click()">
                                        <i class="fas fa-upload"></i> 上传文件填充
                                    </button>
                                </div>
                                <input ref="requirementsInput" type="file" class="hidden" accept=".txt,.md,.pdf,.docx" @change="(e)=>handleUploadField(e, 'requirements')">
                            </div>
                            <textarea v-model="taskConfig.requirements" rows="4" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-4 py-3 text-sm focus:ring-2 focus:ring-blue-200 focus:border-transparent transition resize-none" placeholder="在此输入详细的评审侧重点、硬性条件、评分注意事项..."></textarea>
                        </div>

                        <div class="space-y-1">
                            <div class="flex items-center justify-between">
                                <label class="block text-xs font-bold text-slate-400 ml-1">打分示例说明 (Sample Note)</label>
                                <div class="flex items-center gap-3">
                                    <button class="text-xs text-slate-500 hover:text-slate-700 hover:underline" @click="applySampleTemplate">使用默认模板</button>
                                    <button class="text-xs text-blue-600 hover:underline flex items-center gap-1" @click="sampleInput.click()">
                                        <i class="fas fa-upload"></i> 上传文件填充
                                    </button>
                                </div>
                                <input ref="sampleInput" type="file" class="hidden" accept=".txt,.md,.pdf,.docx" @change="(e)=>handleUploadField(e, 'sample_note')">
                            </div>
                            <textarea v-model="taskConfig.sample_note" rows="4" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-4 py-3 text-sm focus:ring-2 focus:ring-blue-200 focus:border-transparent transition resize-none" placeholder="描述满分案例、及格线标准、常见扣分点等..."></textarea>
                        </div>

                        <div class="space-y-1">
                            <div class="flex items-center justify-between">
                                <label class="block text-xs font-bold text-slate-400 ml-1">用户提示词 (User Prompt)</label>
                                <button class="text-xs text-blue-600 hover:underline flex items-center gap-1" @click="promptInput.click()">
                                    <i class="fas fa-upload"></i> 上传文件填充
                                </button>
                                <input ref="promptInput" type="file" class="hidden" accept=".txt,.md,.pdf,.docx" @change="(e)=>handleUploadField(e, 'user_prompt')">
                            </div>
                            <textarea v-model="taskConfig.user_prompt" rows="6" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-4 py-3 text-sm focus:ring-2 focus:ring-blue-200 focus:border-transparent transition font-mono text-xs" placeholder="在此粘贴或编辑最终注入给模型的完整提示词模板..."></textarea>
                        </div>
                    </div>

                    <!-- Model Config Tab -->
                    <div v-if="activeTab === 'model'" class="space-y-6 pt-2">
                        <div>
                            <label class="block text-xs font-bold text-slate-400 uppercase mb-2 ml-1">API Base URL</label>
                            <input v-model="baseUrl" type="text" placeholder="https://api.moonshot.cn/v1" 
                                   class="w-full bg-slate-50 border border-slate-200 rounded-xl px-4 py-3 text-sm font-medium text-slate-700 focus:ring-2 focus:ring-blue-500 focus:border-transparent outline-none transition">
                            <p class="text-xs text-slate-400 mt-1.5 ml-1">兼容 OpenAI 格式的接口地址</p>
                        </div>
                        
                        <div>
                            <label class="block text-xs font-bold text-slate-400 uppercase mb-2 ml-1">API Key</label>
                            <div class="relative">
                                <input v-model="apiKey" :type="showKey ? 'text' : 'password'" placeholder="sk-..." 
                                       class="w-full bg-slate-50 border border-slate-200 rounded-xl pl-4 pr-10 py-3 text-sm font-medium text-slate-700 focus:ring-2 focus:ring-blue-500 focus:border-transparent outline-none transition">
                                <button @click="showKey = !showKey" class="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600">
                                    <i class="fas" :class="showKey ? 'fa-eye-slash' : 'fa-eye'"></i>
                                </button>
                            </div>
                            <p class="text-xs text-slate-400 mt-1.5 ml-1">您的 API Key 仅保存在本地配置中</p>
                        </div>
                    </div>

                </div>
                
                <!-- Footer Action -->
                <div class="p-4 border-t border-slate-100 bg-slate-50/50 flex justify-end">
                    <button @click="saveTaskConfig" class="px-6 py-2.5 bg-blue-600 hover:bg-blue-700 text-white rounded-xl text-sm font-bold shadow-sm shadow-blue-200 transition active:scale-95">
                        <i class="fas fa-save mr-1"></i> 保存配置
                    </button>
                </div>
            </div>

            <!-- Right: Mode Selection (Span 1) -->
            <div class="flex flex-col gap-4 h-full">
                
                <!-- Single Mode -->
                <button @click="selectMode('single')" 
                        class="flex-1 group relative bg-white hover:bg-blue-50 p-6 rounded-2xl border-2 border-slate-100 hover:border-blue-500 transition-all duration-300 text-left shadow-lg hover:shadow-2xl hover:-translate-y-1 overflow-hidden flex flex-col justify-center">
                    <div class="absolute top-0 right-0 p-4 opacity-10 group-hover:opacity-20 transition">
                        <i class="fas fa-file-contract text-8xl text-blue-600"></i>
                    </div>
                    <div class="w-14 h-14 bg-blue-100 rounded-2xl flex items-center justify-center text-blue-600 text-2xl mb-4 group-hover:bg-blue-600 group-hover:text-white transition-colors shadow-sm">
                        <i class="fas fa-user-edit"></i>
                    </div>
                    <h3 class="text-xl font-bold text-slate-800 mb-2 group-hover:text-blue-700">单项目精细评审</h3>
                    <p class="text-slate-500 text-sm leading-relaxed group-hover:text-slate-600">
                        针对单个项目的全量佐证材料进行深度分析、逐项评分与人工复核。适合详细审查与调整。
                    </p>
                </button>

                <!-- Batch Mode -->
                <button @click="selectMode('batch')" 
                        class="flex-1 group relative bg-white hover:bg-indigo-50 p-6 rounded-2xl border-2 border-slate-100 hover:border-indigo-500 transition-all duration-300 text-left shadow-lg hover:shadow-2xl hover:-translate-y-1 overflow-hidden flex flex-col justify-center">
                     <div class="absolute top-0 right-0 p-4 opacity-10 group-hover:opacity-20 transition">
                        <i class="fas fa-layer-group text-8xl text-indigo-600"></i>
                    </div>
                    <div class="w-14 h-14 bg-indigo-100 rounded-2xl flex items-center justify-center text-indigo-600 text-2xl mb-4 group-hover:bg-indigo-600 group-hover:text-white transition-colors shadow-sm">
                        <i class="fas fa-rocket"></i>
                    </div>
                    <h3 class="text-xl font-bold text-slate-800 mb-2 group-hover:text-indigo-700">批量自动化评审</h3>
                    <p class="text-slate-500 text-sm leading-relaxed group-hover:text-slate-600">
                        批量上传多个项目 ZIP 包，队列式自动评审。实时监控总进度，一键导出汇总报表。
                    </p>
                </button>

            </div>
        </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useReviewData } from '../composables/useReviewData'

const emit = defineEmits(['mode-selected'])

const activeTab = ref('task')
const apiKey = ref('')
const baseUrl = ref('https://api.moonshot.cn/v1')
const showKey = ref(false)
const { taskConfig, fetchTaskConfig, saveTaskConfig, uploadTaskField, criteriaInfo, uploadCriteria, fetchCriteriaInfo } = useReviewData()
const requirementsInput = ref(null)
const sampleInput = ref(null)
const promptInput = ref(null)
const criteriaInput = ref(null)

const criteriaName = computed(() => {
    if (!criteriaInfo.value || !criteriaInfo.value.active_file) return ''
    return criteriaInfo.value.active_file.split(/[\\/]/).pop()
})

const sampleTemplate = `示例/打分说明模板：
- 满分案例：描述达到满分的关键要素（覆盖范围、数据/案例的深度与数量、时效性）
- 及格线：最低达标条件（必须具备的核心要素）
- 常见扣分点：材料缺失、无量化、无时间/范围/频次说明、仅口号无佐证
- 评分参考：完全满足给满分；部分满足按完成度给中间分并说明缺口；缺失给 0 分`

const selectMode = async (mode) => {
    // Save model config if provided
    if (apiKey.value) {
        try {
            await fetch('/api/config', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    apiKey: apiKey.value,
                    baseUrl: baseUrl.value
                })
            })
        } catch(e) {
            console.error("Config save failed", e)
        }
    }
    // Save task config before entering
    await saveTaskConfig()
    emit('mode-selected', mode)
}

const handleUploadField = async (e, field) => {
    const file = e.target.files?.[0]
    if (!file) return
    await uploadTaskField(file, field)
    e.target.value = ''
}

const handleCriteriaUpload = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    await uploadCriteria(file)
    e.target.value = ''
}

const applySampleTemplate = () => {
    taskConfig.value.sample_note = sampleTemplate
}

onMounted(() => {
    fetchTaskConfig()
    fetchCriteriaInfo()
})
</script>