<template>
  <div class="h-screen w-screen flex flex-col bg-slate-50 relative overflow-hidden">
    <!-- Header -->
    <div class="h-16 bg-white border-b border-slate-200 px-8 flex items-center justify-between shrink-0 shadow-sm z-10">
        <div class="flex items-center gap-4">
            <button @click="$emit('back')" class="w-8 h-8 rounded-full bg-slate-100 hover:bg-slate-200 flex items-center justify-center text-slate-500 transition">
                <i class="fas fa-arrow-left"></i>
            </button>
            <h1 class="text-lg font-bold text-slate-800 tracking-tight flex items-center gap-2">
                <i class="fas fa-layer-group text-indigo-600"></i> 
                批量自动化评审中心
            </h1>
        </div>
        <div class="flex items-center gap-3">
             <div v-if="isRunning" class="flex items-center gap-2 px-3 py-1 bg-blue-50 text-blue-600 rounded-full text-xs font-bold animate-pulse">
                <i class="fas fa-circle text-[8px]"></i> 运行中
             </div>
        </div>
    </div>

    <!-- Main Content -->
    <div class="flex-1 overflow-hidden p-8 flex gap-8">
        
        <!-- Left: Upload & Controls -->
        <div class="w-1/3 flex flex-col gap-6">
            
            <!-- Upload Zone -->
            <div class="bg-white rounded-2xl shadow-sm border border-slate-200 p-6 flex flex-col h-full">
                <h3 class="font-bold text-slate-700 mb-4 flex items-center gap-2">
                    <span class="w-6 h-6 rounded-full bg-slate-100 text-slate-500 flex items-center justify-center text-xs">1</span>
                    项目文件导入
                </h3>
                
                <div class="flex-1 border-2 border-dashed border-slate-200 rounded-xl bg-slate-50 hover:bg-slate-100 transition cursor-pointer relative group flex flex-col items-center justify-center text-center p-6"
                     @click="triggerFileSelect"
                     @dragover.prevent @drop.prevent="handleDrop">
                    <input type="file" ref="fileInput" multiple accept=".zip" class="hidden" @change="handleFileSelect">

                    <div v-if="uploadedFiles.length === 0" class="space-y-3">
                        <i class="fas fa-cloud-upload-alt text-5xl text-slate-300 group-hover:text-indigo-500 transition"></i>
                        <p class="text-slate-600 font-medium">点击或拖入项目 ZIP 包</p>
                        <p class="text-slate-400 text-xs">支持批量选择</p>
                    </div>

                    <div v-else class="w-full h-full overflow-y-auto pr-2">
                        <div class="grid grid-cols-1 gap-2 text-left">
                            <div v-for="f in uploadedFiles" :key="f.name" class="flex items-center justify-between text-xs bg-white px-3 py-2.5 rounded border border-slate-200 shadow-sm">
                                <div class="flex items-center gap-2 flex-1 min-w-0">
                                    <i class="fas fa-file-archive text-amber-500"></i>
                                    <span class="font-mono text-slate-600 truncate">{{ f.name }}</span>
                                </div>
                                <div class="text-right text-[11px] text-slate-400 leading-tight flex items-center gap-3">
                                    <div class="text-right">
                                        <div v-if="f.mtime"><i class="fas fa-clock mr-1"></i>{{ formatTime(f.mtime) }}</div>
                                        <div><i class="fas fa-database mr-1"></i>{{ formatSize(f.size) }}</div>
                                    </div>
                                    <button class="text-rose-500 hover:text-rose-600" title="删除" @click.stop="deleteFile(f.name)">
                                        <i class="fas fa-trash-alt"></i>
                                    </button>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Action Button -->
                <div class="mt-6">
                    <button v-if="!isRunning && !isFinished" 
                            @click="startBatch" 
                            :disabled="uploadedFiles.length === 0"
                            class="w-full bg-indigo-600 hover:bg-indigo-700 disabled:bg-slate-300 disabled:cursor-not-allowed text-white py-4 rounded-xl font-bold shadow-lg shadow-indigo-200 transition active:scale-95 flex items-center justify-center gap-2 text-lg">
                        <i class="fas fa-play"></i> 开始批量评审
                    </button>
                    
                    <button v-if="isFinished" 
                            @click="resetBatch" 
                            class="w-full bg-white border border-slate-200 text-slate-600 hover:bg-slate-50 py-4 rounded-xl font-bold transition flex items-center justify-center gap-2">
                        <i class="fas fa-redo"></i> 重置并开始新任务
                    </button>
                </div>
            </div>
        </div>

        <!-- Right: Progress & Results -->
        <div class="w-2/3 flex flex-col gap-6">
            
            <!-- Progress Monitor -->
            <div class="bg-white rounded-2xl shadow-sm border border-slate-200 p-6">
                <h3 class="font-bold text-slate-700 mb-6 flex items-center gap-2">
                    <span class="w-6 h-6 rounded-full bg-slate-100 text-slate-500 flex items-center justify-center text-xs">2</span>
                    实时监控
                </h3>

                <div v-if="isRunning || isFinished">
                    <div class="flex justify-between items-end mb-2">
                         <div>
                            <div class="text-xs text-slate-400 font-bold uppercase tracking-wider mb-1">正在处理</div>
                            <div class="text-lg font-bold text-slate-800">{{ currentProjectName || '初始化中...' }}</div>
                         </div>
                         <div class="text-3xl font-mono font-bold text-indigo-600">{{ currentProject }}<span class="text-lg text-slate-300">/{{ totalProjects }}</span></div>
                    </div>
                    
                    <div class="w-full bg-slate-100 rounded-full h-4 mb-6 overflow-hidden shadow-inner">
                        <div class="bg-indigo-600 h-full transition-all duration-500 relative" :style="{width: (currentProject/totalProjects*100) + '%'}">
                            <div class="absolute inset-0 bg-white/20 w-full h-full animate-[shimmer_2s_infinite_linear]" style="background-image: linear-gradient(90deg, transparent, rgba(255,255,255,0.5), transparent);"></div>
                        </div>
                    </div>

                    <div class="bg-slate-900 rounded-xl p-4 font-mono text-xs h-64 overflow-y-auto custom-scrollbar flex flex-col-reverse">
                         <div class="space-y-1">
                             <!-- Reverse order logically handled by flex-col-reverse or array reverse -->
                             <div v-for="(log, i) in reversedLogs" :key="i" class="border-l-2 border-slate-700 pl-3 py-0.5">
                                 <span class="text-slate-500 mr-2">[{{ new Date().toLocaleTimeString() }}]</span>
                                 <span :class="getLogClass(log)">{{ log }}</span>
                             </div>
                         </div>
                    </div>
                </div>
                
                <div v-else class="h-80 flex flex-col items-center justify-center text-slate-300 border-2 border-dashed border-slate-100 rounded-xl bg-slate-50/50">
                    <i class="fas fa-chart-line text-4xl mb-3"></i>
                    <p class="text-sm">任务启动后显示实时进度</p>
                </div>
            </div>

            <!-- Results -->
            <div v-if="completedProjects.length > 0" class="bg-white rounded-2xl shadow-sm border border-slate-200 p-6 flex flex-col gap-4 animate-fade-in-up">
                 <h3 class="font-bold text-slate-700 flex items-center gap-2">
                    <span class="w-6 h-6 rounded-full bg-slate-100 text-slate-500 flex items-center justify-center text-xs">3</span>
                    评审结果明细
                </h3>
                <div class="grid grid-cols-1 gap-2 max-h-60 overflow-y-auto pr-2 custom-scrollbar">
                    <div v-for="p in completedProjects" :key="p.name" class="flex items-center justify-between bg-slate-50 border border-slate-200 p-3 rounded-lg">
                        <div class="flex items-center gap-3">
                            <div class="w-8 h-8 rounded-full bg-indigo-100 text-indigo-600 flex items-center justify-center font-bold text-xs">
                                {{ p.score }}
                            </div>
                            <span class="font-bold text-slate-700 text-sm">{{ p.name }}</span>
                        </div>
                        <a :href="`/api/batch/report/${p.report_file}`" target="_blank" class="text-xs bg-white border border-slate-300 hover:bg-slate-50 text-slate-600 px-3 py-1.5 rounded-md transition flex items-center gap-2">
                            <i class="fas fa-download text-slate-400"></i> 下载详情
                        </a>
                    </div>
                </div>
            </div>

            <div v-if="isFinished" class="bg-gradient-to-br from-emerald-50 to-teal-50 rounded-2xl border border-emerald-100 p-6 flex items-center justify-between animate-fade-in-up">
                <div>
                    <h3 class="font-bold text-emerald-800 text-lg mb-1"><i class="fas fa-check-circle text-emerald-500 mr-2"></i>批量评审完成</h3>
                    <p class="text-emerald-600/80 text-sm">共完成 {{ totalProjects }} 个项目的自动化评分</p>
                </div>
                <button @click="downloadReport" class="bg-emerald-600 hover:bg-emerald-700 text-white px-8 py-4 rounded-xl font-bold shadow-lg shadow-emerald-200 transition active:scale-95 flex items-center gap-3">
                    <i class="fas fa-file-excel text-xl"></i>
                    下载汇总报告
                </button>
            </div>
        </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'

const fileInput = ref(null)
const uploadedFiles = ref([])
const isRunning = ref(false)
const isFinished = ref(false)
const logs = ref([])
const currentProject = ref(0)
const totalProjects = ref(0)
const currentProjectName = ref('')
const completedProjects = ref([])

const reversedLogs = computed(() => [...logs.value].reverse())
const getLogClass = (log) => {
    if (log.includes('❌')) return 'text-red-400 font-bold'
    if (log.includes('✅')) return 'text-emerald-400 font-bold'
    if (log.includes('🎉')) return 'text-yellow-400 font-bold'
    if (log.includes('🔹')) return 'text-blue-300 text-xs'
    if (log.includes('⚠️')) return 'text-amber-400 font-bold'
    return 'text-slate-300'
}

const triggerFileSelect = () => fileInput.value.click()

const handleFileSelect = (e) => {
    const files = Array.from(e.target.files)
    uploadFiles(files)
}

const handleDrop = (e) => {
    const files = Array.from(e.dataTransfer.files).filter(f => f.name.endsWith('.zip'))
    uploadFiles(files)
}

const loadExistingFiles = async () => {
    try {
        const res = await fetch('/api/batch/files')
        if (res.ok) {
            const data = await res.json()
            uploadedFiles.value = (data.files || [])
        }
    } catch (e) {
        console.error('Failed to load batch files', e)
    }
}

const uploadFiles = async (files) => {
    if(!files.length) return
    
    const formData = new FormData()
    files.forEach(f => formData.append('files', f))
    
    try {
        const res = await fetch('/api/batch/upload', {
            method: 'POST',
            body: formData
        })
        if (res.ok) {
            await loadExistingFiles()
        }
    } catch(e) {
        alert("Upload failed")
    }
}

const deleteFile = async (name) => {
    if (!confirm(`确认删除 ${name} 吗？`)) return
    try {
        const res = await fetch('/api/batch/delete', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({name})
        })
        if (res.ok) {
            await loadExistingFiles()
        } else {
            const err = await res.json().catch(() => ({}))
            alert(err.error || '删除失败')
        }
    } catch (e) {
        alert("删除失败")
    }
}

const startBatch = async () => {
    isRunning.value = true
    try {
        const res = await fetch('/api/batch/run', {method: 'POST'})
        if(res.ok) {
            pollStatus()
        }
    } catch(e) {
        alert("Start failed")
        isRunning.value = false
    }
}

const pollStatus = async () => {
    const interval = setInterval(async () => {
        try {
            const res = await fetch('/api/batch/status')
            const data = await res.json()
            
            logs.value = data.logs || []
            currentProject.value = data.current_project
            totalProjects.value = data.total_projects
            currentProjectName.value = data.current_project_name
            completedProjects.value = data.completed_projects || []
            
            if (logs.value.some(l => l.includes('批量评审完成'))) {
                clearInterval(interval)
                isRunning.value = false
                isFinished.value = true
            }
        } catch(e) {
            clearInterval(interval)
        }
    }, 1000)
}

const downloadReport = () => {
    window.open('/api/batch/download', '_blank')
}

const resetBatch = () => {
    logs.value = []
    completedProjects.value = []
    isFinished.value = false
    isRunning.value = false
    currentProject.value = 0
    currentProjectName.value = ''
    loadExistingFiles()
}

const formatSize = (bytes) => {
    if (!bytes && bytes !== 0) return '待处理'
    if (bytes >= 1024 * 1024) return (bytes / 1024 / 1024).toFixed(1) + ' MB'
    if (bytes >= 1024) return (bytes / 1024).toFixed(1) + ' KB'
    return bytes + ' B'
}

const formatTime = (ts) => {
    if (!ts) return ''
    const d = new Date(ts * 1000)
    return d.toLocaleString()
}

onMounted(() => {
    loadExistingFiles()
})
</script>

<style scoped>
.custom-scrollbar::-webkit-scrollbar { width: 4px; }
.custom-scrollbar::-webkit-scrollbar-track { background: transparent; }
.custom-scrollbar::-webkit-scrollbar-thumb { background: #334155; border-radius: 2px; }
@keyframes shimmer { 100% { transform: translateX(100%); } }
</style>
