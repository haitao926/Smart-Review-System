<template>
  <div v-if="showSettingsModal" class="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center p-6">
    <div class="bg-white rounded-2xl shadow-2xl w-full max-w-4xl max-h-[90vh] overflow-hidden flex flex-col">
      <div class="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
        <div>
          <h3 class="text-lg font-bold text-slate-800">评审任务设置</h3>
          <p class="text-xs text-slate-400">配置任务信息、提示词与评分要求</p>
        </div>
        <button @click="showSettingsModal = false" class="w-10 h-10 rounded-full bg-slate-100 hover:bg-slate-200 text-slate-500 flex items-center justify-center">
          <i class="fas fa-times"></i>
        </button>
      </div>
      <div class="p-6 space-y-4 overflow-auto">
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div class="space-y-2">
            <label class="text-xs font-bold text-slate-500">任务名称</label>
            <input v-model="taskConfig.task_name" class="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-200" placeholder="例如：XX比赛作品评审">
          </div>
          <div class="space-y-2">
            <label class="text-xs font-bold text-slate-500">示例/打分说明</label>
            <input v-model="taskConfig.sample_note" class="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-200" placeholder="例如：满分案例、及格线描述">
          </div>
        </div>
        <div class="space-y-2">
          <label class="text-xs font-bold text-slate-500">任务介绍</label>
          <textarea v-model="taskConfig.task_intro" rows="3" class="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-200" placeholder="简要描述比赛/项目背景、目标"></textarea>
        </div>
        <div class="space-y-2">
          <label class="text-xs font-bold text-slate-500">评审要求</label>
          <textarea v-model="taskConfig.requirements" rows="3" class="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-200" placeholder="评审侧重点、硬性条件、评分注意事项"></textarea>
        </div>
        <div class="space-y-2">
          <label class="text-xs font-bold text-slate-500">用户提示词（将直接注入AI提示）</label>
          <textarea v-model="taskConfig.user_prompt" rows="6" class="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-200" placeholder="可粘贴更详细的提示词模板"></textarea>
          <p class="text-xs text-slate-400">建议包含：评分角度、案例/数据要求、常见缺陷、输出格式强化等。</p>
        </div>
        <div class="space-y-2">
          <label class="text-xs font-bold text-slate-500">项目评语模板（可用于后续扩展）</label>
          <textarea v-model="taskConfig.general_comment_template" rows="3" class="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-200" placeholder="例如：整体情况+优点+不足+建议"></textarea>
        </div>
      </div>
      <div class="px-6 py-4 border-t border-slate-100 bg-slate-50 flex justify-end gap-3">
        <button @click="showSettingsModal = false" class="px-4 py-2 text-sm bg-white border border-slate-200 rounded-lg text-slate-600 hover:bg-slate-100">取消</button>
        <button @click="saveTaskConfig" class="px-4 py-2 text-sm bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-bold shadow-sm">保存设置</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { useReviewData } from '../composables/useReviewData'

const { showSettingsModal, taskConfig, fetchTaskConfig, saveTaskConfig } = useReviewData()

onMounted(() => {
  fetchTaskConfig()
})
</script>
