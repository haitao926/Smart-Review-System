<template>
  <div v-if="previewUrl" class="fixed inset-0 z-50 modal-mask flex items-center justify-center p-8 fade-in">
    <div class="bg-white rounded-2xl shadow-2xl w-full h-full max-w-7xl flex flex-col overflow-hidden relative ring-1 ring-slate-900/5">
        <button @click="closePreview" class="absolute top-4 right-4 z-20 w-10 h-10 bg-slate-900/80 hover:bg-black text-white rounded-full flex items-center justify-center transition backdrop-blur-sm shadow-lg"><i class="fas fa-times"></i></button>
        <div class="h-full bg-slate-100 flex items-center justify-center p-2 relative">
                <img v-if="previewType === 'image'" :src="previewUrl" class="max-w-full max-h-full object-contain shadow-2xl rounded-lg">
                <iframe v-else-if="previewType === 'pdf'" :src="previewUrl" class="w-full h-full shadow-2xl rounded-lg border-0 bg-white"></iframe>
                <div v-else-if="previewType === 'text'" class="w-full h-full bg-white rounded-2xl shadow-inner border border-slate-200 overflow-hidden flex flex-col">
                    <div class="px-4 py-2 text-xs text-slate-500 border-b border-slate-100 bg-slate-50 flex items-center gap-2">
                        <i class="fas fa-file-alt text-slate-400"></i> 文本预览
                    </div>
                    <pre class="flex-1 m-0 p-4 overflow-auto whitespace-pre-wrap text-sm text-slate-800 bg-white">{{ previewContent }}</pre>
                    <a :href="previewUrl" target="_blank" class="px-4 py-2 text-xs text-blue-600 border-t border-slate-100 bg-slate-50 hover:bg-blue-50 flex items-center gap-2">
                        <i class="fas fa-download"></i> 下载原文件
                    </a>
                </div>
                <div v-else class="text-center p-12 bg-white rounded-2xl shadow-lg max-w-md">
                    <i class="fas fa-file-circle-exclamation text-5xl text-slate-200 mb-6"></i>
                    <h3 class="text-lg font-bold text-slate-800 mb-2">无法预览此文件</h3>
                    <a :href="previewUrl" target="_blank" class="block w-full px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-bold transition shadow-lg shadow-blue-200">下载并查看</a>
                </div>
        </div>
    </div>
  </div>
</template>

<script setup>
import { useReviewData } from '../composables/useReviewData'
const { previewUrl, previewType, previewContent, closePreview } = useReviewData()
</script>
