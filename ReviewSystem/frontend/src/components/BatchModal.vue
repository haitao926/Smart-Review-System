<template>
  <div v-if="showBatchModal" class="fixed inset-0 z-[70] modal-mask flex items-center justify-center p-8 fade-in">
    <div class="bg-white rounded-2xl shadow-2xl w-full max-w-2xl flex flex-col overflow-hidden relative max-h-[90vh]">
        
        <!-- Header -->
        <div class="px-6 py-4 border-b border-slate-100 flex justify-between items-center bg-slate-50">
            <h3 class="font-bold text-slate-800 text-lg flex items-center gap-2">
                <i class="fas fa-layer-group text-blue-600"></i> 批量项目评审中心
            </h3>
            <button @click="showBatchModal = false" class="w-8 h-8 rounded-full hover:bg-slate-200 flex items-center justify-center text-slate-400 hover:text-slate-600 transition">
                <i class="fas fa-times"></i>
            </button>
        </div>

        <!-- Body -->
        <div class="p-8 overflow-y-auto">
            
            <!-- Step 1: Upload -->
            <div class="mb-8">
                <h4 class="text-sm font-bold text-slate-700 mb-3 uppercase tracking-wider">1. 上传项目文件包 (ZIP)</h4>
                <div class="border-2 border-dashed border-slate-200 rounded-xl p-8 text-center bg-slate-50 hover:bg-slate-100 transition cursor-pointer relative group"
                     @click="triggerFileSelect"
                     @dragover.prevent @drop.prevent="handleDrop">
                    <input type="file" ref="fileInput" multiple accept=".zip" class="hidden" @change="handleFileSelect">
                    <i class="fas fa-cloud-upload-alt text-4xl text-slate-300 group-hover:text-blue-500 mb-3 transition"></i>
                    <p class="text-slate-600 font-medium text-sm">点击选择或拖入多个 ZIP 文件</p>
                    <p class="text-slate-400 text-xs mt-1">每个 ZIP 应包含一个项目的完整资料</p>
                </div>
                
                <!-- File List -->
                <div v-if="uploadedFiles.length" class="mt-4 space-y-2">
                    <div v-for="f in uploadedFiles" :key="f.name" class="flex items-center justify-between text-xs bg-slate-50 px-3 py-2 rounded border border-slate-100">
                        <span class="font-mono text-slate-600 truncate max-w-[80%]">{{ f.name }}</span>
                        <span class="text-green-600 font-bold"><i class="fas fa-check"></i> 待处理</span>
                    </div>
                </div>
            </div>

            <!-- Step 2: Run -->
            <div class="mb-8" v-if="uploadedFiles.length || isRunning">
                <h4 class="text-sm font-bold text-slate-700 mb-3 uppercase tracking-wider">2. 执行评审</h4>
                
                <div v-if="!isRunning && !isFinished" class="flex justify-center">
                    <button @click="startBatch" class="bg-blue-600 hover:bg-blue-700 text-white px-8 py-3 rounded-xl font-bold shadow-lg shadow-blue-200 transition active:scale-95 flex items-center gap-2">
                        <i class="fas fa-play"></i> 开始批量评审 ({{ uploadedFiles.length }} 个项目)
                    </button>
                </div>

                <div v-else class="bg-slate-50 rounded-xl p-4 border border-slate-200">
                    <div class="flex justify-between text-sm font-bold text-slate-700 mb-2">
                        <span>正在处理: {{ currentProjectName }}</span>
                        <span>{{ currentProject }}/{{ totalProjects }}</span>
                    </div>
                    <div class="w-full bg-slate-200 rounded-full h-2 mb-4 overflow-hidden">
                        <div class="bg-blue-600 h-full transition-all duration-500" :style="{width: (currentProject/totalProjects*100) + '%'}"></div>
                    </div>
                    <div class="h-32 overflow-y-auto bg-black text-green-400 font-mono text-xs p-3 rounded leading-relaxed">
                        <div v-for="(log, i) in logs" :key="i">{{ log }}</div>
                    </div>
                </div>
            </div>

            <!-- Step 3: Result -->
            <div v-if="isFinished" class="text-center animate-fade-in">
                <h4 class="text-sm font-bold text-slate-700 mb-3 uppercase tracking-wider">3. 评审完成</h4>
                <div class="flex justify-center gap-4">
                    <button @click="downloadReport" class="bg-emerald-600 hover:bg-emerald-700 text-white px-6 py-3 rounded-xl font-bold shadow-lg shadow-emerald-200 transition flex items-center gap-2">
                        <i class="fas fa-file-excel"></i> 下载汇总报告
                    </button>
                    <button @click="resetBatch" class="bg-white border border-slate-200 text-slate-600 px-6 py-3 rounded-xl font-bold hover:bg-slate-50 transition">
                        重置
                    </button>
                </div>
            </div>

        </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { useReviewData } from '../composables/useReviewData'

const { showBatchModal } = useReviewData()
const fileInput = ref(null)
const uploadedFiles = ref([])
const isRunning = ref(false)
const isFinished = ref(false)
const logs = ref([])
const currentProject = ref(0)
const totalProjects = ref(0)
const currentProjectName = ref('')

const triggerFileSelect = () => fileInput.value.click()

const handleFileSelect = (e) => {
    const files = Array.from(e.target.files)
    uploadFiles(files)
}

const handleDrop = (e) => {
    const files = Array.from(e.dataTransfer.files).filter(f => f.name.endsWith('.zip'))
    uploadFiles(files)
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
        const data = await res.json()
        if (res.ok) {
            uploadedFiles.value = [...uploadedFiles.value, ...files] // Just for UI display
        }
    } catch(e) {
        alert("Upload failed")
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
            
            // Check global progress via ReviewData (optional, or rely on logs)
            // If logs say "Completed", stop.
            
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
    uploadedFiles.value = []
    logs.value = []
    isFinished.value = false
    isRunning.value = false
    currentProject.value = 0
}

</script>

<style scoped>
.modal-mask { background: rgba(15, 23, 42, 0.9); backdrop-filter: blur-sm; }
.fade-in { animation: fadeIn 0.3s ease-out; }
@keyframes fadeIn { from { opacity: 0; transform: scale(0.95); } to { opacity: 1; transform: scale(1); } }
</style>