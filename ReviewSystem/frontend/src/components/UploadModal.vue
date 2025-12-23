<template>
  <div v-if="showUploadModal" class="fixed inset-0 z-50 modal-mask flex items-center justify-center p-8 fade-in">
    <div class="bg-white rounded-2xl shadow-2xl w-full max-w-2xl flex flex-col overflow-hidden relative">
        <div class="px-6 py-4 border-b border-slate-100 flex justify-between items-center bg-slate-50">
            <h3 class="font-bold text-slate-800 text-lg flex items-center gap-2"><i class="fas fa-cloud-upload-alt text-blue-600"></i> 上传补充材料</h3>
            <button @click="showUploadModal = false" class="text-slate-400 hover:text-slate-600"><i class="fas fa-times text-xl"></i></button>
        </div>
        
        <div class="p-8">
            <!-- Drop Zone -->
            <div class="upload-zone rounded-2xl p-10 text-center cursor-pointer mb-6 flex flex-col items-center justify-center relative transition-all duration-200"
                 @click="$refs.fileInput.click()"
                 @dragover.prevent="isDragging = true"
                 @dragleave.prevent="isDragging = false"
                 @drop.prevent="handleDrop"
                 :class="{'dragging bg-blue-50 border-blue-400': isDragging, 'bg-slate-50 border-slate-200': !isDragging && !uploading}">
                
                <input type="file" ref="fileInput" class="hidden" @change="handleFileSelect" accept=".zip,.doc,.docx,.pdf,.jpg,.png">
                
                <div v-if="!uploading">
                    <div class="w-16 h-16 bg-blue-50 text-blue-500 rounded-full flex items-center justify-center mb-4 text-2xl transition-transform" :class="{'scale-110': isDragging}"><i class="fas fa-file-import"></i></div>
                    <p class="text-slate-600 font-bold text-lg mb-1">点击或拖拽文件到此处</p>
                    <p class="text-slate-400 text-sm">支持 .zip (推荐), .docx, .pdf</p>
                </div>
                <div v-else class="text-center py-4">
                    <div class="w-12 h-12 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin mb-4 mx-auto"></div>
                    <p class="text-blue-600 font-bold">正在上传并解压...</p>
                </div>
            </div>
        </div>

        <div class="p-6 border-t border-slate-100 bg-slate-50 text-right">
            <button @click="showUploadModal = false" class="px-6 py-2.5 bg-slate-200 hover:bg-slate-300 text-slate-700 rounded-lg font-bold transition mr-3" :disabled="uploading">取消</button>
        </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useReviewData } from '../composables/useReviewData'

const { showUploadModal, triggerAI } = useReviewData()
const fileInput = ref(null)
const uploading = ref(false)
const isDragging = ref(false)

const handleUpload = async (file) => {
    if (!file) return
    uploading.value = true
    const formData = new FormData()
    formData.append('file', file)
    
    try {
        const res = await fetch('/api/upload', {method: 'POST', body: formData})
        const data = await res.json()
        if(res.ok) {
            const doStart = confirm(`上传成功！已解压 ${data.files_count} 个文件。\n\n是否立即启动 AI 智能评审？`);
            showUploadModal.value = false
            if (doStart) {
                triggerAI(true);
            }
        } else {
            alert("上传失败: " + (data.error || '未知错误'))
        }
    } catch(e) {
        alert("上传请求出错")
        console.error(e)
    } finally {
        uploading.value = false
        if (fileInput.value) fileInput.value.value = '' // Reset input
    }
}

const handleFileSelect = (e) => {
    if(e.target.files.length) handleUpload(e.target.files[0])
}

const handleDrop = (e) => {
    isDragging.value = false
    if(e.dataTransfer.files.length) handleUpload(e.dataTransfer.files[0])
}
</script>

<style scoped>
.modal-mask { background: rgba(15, 23, 42, 0.85); backdrop-filter: blur(4px); }
.fade-in { animation: fadeIn 0.2s ease-out; }
@keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
.upload-zone { border: 2px dashed; }
</style>