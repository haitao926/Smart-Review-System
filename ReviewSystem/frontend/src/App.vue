<template>
  <div class="h-screen w-screen font-sans text-slate-600 bg-slate-50">
    
    <!-- View: Home -->
    <Home v-if="currentView === 'home'" @mode-selected="handleModeSelect" />

    <!-- View: Single Project Review -->
    <div v-else-if="currentView === 'single'" class="flex h-full w-full animate-fade-in">
        <SideNav />
        <Workspace />
        <ControlPanel :is-single-mode="true" /> <!-- Hide batch button -->

        <PreviewModal />
        <UploadModal />
        <ProgressModal />
        <SettingsModal />
        
        <!-- Back Button Overlay -->
        <button @click="currentView = 'home'" class="fixed top-4 right-4 z-[60] w-10 h-10 bg-white rounded-full shadow-md flex items-center justify-center text-slate-400 hover:text-slate-700 transition" title="返回首页">
            <i class="fas fa-home"></i>
        </button>
    </div>

    <!-- View: Batch Project Review -->
    <BatchDashboard v-else-if="currentView === 'batch'" @back="currentView = 'home'" />

  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import Home from './components/Home.vue'
import BatchDashboard from './components/BatchDashboard.vue'

import SideNav from './components/SideNav.vue'
import Workspace from './components/Workspace.vue'
import ControlPanel from './components/ControlPanel.vue'
import PreviewModal from './components/PreviewModal.vue'
import UploadModal from './components/UploadModal.vue'
import ProgressModal from './components/ProgressModal.vue'
import SettingsModal from './components/SettingsModal.vue'
import { useReviewData } from './composables/useReviewData'

const { fetchData, fetchTaskConfig, fetchCriteriaInfo } = useReviewData()
const currentView = ref('home') // home | single | batch

const handleModeSelect = (mode) => {
    currentView.value = mode
    if (mode === 'single') {
        fetchTaskConfig()
        fetchCriteriaInfo()
        fetchData()
    }
}
</script>

<style>
.animate-fade-in { animation: fadeIn 0.5s ease-out; }
@keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
</style>
