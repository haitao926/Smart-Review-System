import { ref, computed } from 'vue'

// 全局状态
const items = ref([])
const selectedItem = ref(null)
const previewUrl = ref(null)
const previewType = ref('')
const previewContent = ref('')
const showUploadModal = ref(false)
const showBatchModal = ref(false)
const showSettingsModal = ref(false)
const isLoading = ref(false)
const progressState = ref({ stage: 'idle', current: 0, total: 0, message: '' })
const criteriaInfo = ref({})
const taskConfig = ref({
    task_name: '通用评审任务',
    task_intro: '',
    requirements: '',
    sample_note: '',
    general_comment_template: '',
    user_prompt: ''
})

export function useReviewData() {
    
    const totalScore = computed(() => items.value.reduce((acc, i) => acc + (parseInt(i.score_actual)||0), 0))
    
    const groupedItems = computed(() => {
        const g = {}
        items.value.forEach(i => {
            if(!g[i.dimension]) g[i.dimension] = []
            g[i.dimension].push(i)
        })
        return g
    })

    const fetchData = async () => {
        try {
            // 若后台正在评审，避免展示历史缓存
            const progRes = await fetch('/api/progress')
            if (progRes.ok) {
                const prog = await progRes.json()
                progressState.value = prog
                const running = !['idle', 'completed', 'error'].includes(prog.stage || '')
                if (running) {
                    items.value = []
                    showUploadModal.value = false
                    return
                }
            }

            const res = await fetch('/api/data')
            if (!res.ok) throw new Error(`HTTP error! status: ${res.status}`)
            const backendData = await res.json()
            if (backendData && Array.isArray(backendData) && backendData.length > 0) {
                items.value = backendData
            } else if (items.value.length === 0) {
                // Only prompt upload if we really have no data
                showUploadModal.value = true
            }
        } catch(e) { 
            console.error('Failed to fetch data:', e) 
        }
    }

    const pollProgress = async () => {
        try {
            const res = await fetch('/api/progress')
            const data = await res.json()
            progressState.value = data
            
            if (data.stage === 'completed') {
                isLoading.value = false
                await fetchData()
                alert("AI 评审完成！")
                return // Stop polling
            } else if (data.stage === 'error') {
                isLoading.value = false
                alert("AI 评审出错: " + data.message)
                return // Stop polling
            } else {
                // Continue polling
                setTimeout(pollProgress, 1000)
            }
        } catch(e) {
            console.error("Poll error", e)
            isLoading.value = false
        }
    }

    const triggerAI = async (skipConfirm = false, targetIds = null) => {
        const isBatch = targetIds && targetIds.length > 0
        const msg = isBatch 
            ? `确定要重新评审选中的 ${targetIds.length} 项吗？` 
            : "确定要启动 AI 评审引擎吗？这将重新分析所有文件。"
            
        if(!skipConfirm && !confirm(msg)) return
        
        isLoading.value = true
        progressState.value = { stage: 'starting', current: 0, total: 0, message: '正在初始化...' }
        items.value = [] // 隐藏旧结果，等待新结果

        try {
            const res = await fetch('/api/start_review', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({ ids: targetIds })
            })
            if (res.ok) {
                // Start polling
                pollProgress()
            } else {
                const err = await res.text()
                try {
                     const jsonErr = JSON.parse(err);
                     alert("AI 分析请求失败: " + (jsonErr.error || err));
                } catch {
                     alert("AI 分析请求失败: " + err);
                }
                isLoading.value = false
            }
        } catch(e) { 
            alert("后端连接失败: " + e) 
            isLoading.value = false
        }
    }

    const exportExcel = () => {
        window.open('/api/export_excel', '_blank')
    }

    const fetchCriteriaInfo = async () => {
        try {
            const res = await fetch('/api/criteria/info')
            if (res.ok) {
                criteriaInfo.value = await res.json()
            }
        } catch (e) {
            console.error('Failed to fetch criteria info', e)
        }
    }

    const fetchTaskConfig = async () => {
        try {
            const res = await fetch('/api/task_config')
            if (res.ok) {
                taskConfig.value = await res.json()
            }
        } catch (e) {
            console.error('Failed to fetch task config', e)
        }
    }

    const saveTaskConfig = async () => {
        try {
            const res = await fetch('/api/task_config', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(taskConfig.value)
            })
            const ret = await res.json()
            if (res.ok) {
                alert('任务配置已保存')
                showSettingsModal.value = false
            } else {
                alert(ret.error || '任务配置保存失败')
            }
        } catch (e) {
            alert('任务配置保存失败')
        }
    }

    const uploadTaskField = async (file, field) => {
        const formData = new FormData()
        formData.append('file', file)
        try {
            const res = await fetch(`/api/task_config/upload_field?field=${encodeURIComponent(field)}`, {
                method: 'POST',
                body: formData
            })
            const ret = await res.json()
            if (res.ok) {
                taskConfig.value[field] = ret.length ? taskConfig.value[field] : taskConfig.value[field]
                // reload to get latest text
                await fetchTaskConfig()
                alert('已从文件填充：' + (ret.filename || ''))
            } else {
                alert(ret.error || '文件读取失败')
            }
        } catch (e) {
            alert('文件上传失败')
        }
    }

    const uploadCriteria = async (file) => {
        const formData = new FormData()
        formData.append('file', file)
        try {
            const res = await fetch('/api/criteria/upload', {
                method: 'POST',
                body: formData
            })
            const ret = await res.json()
            if (res.ok) {
                alert('评分标准已更新：' + ret.path)
                await fetchCriteriaInfo()
                // 清空旧结果，提醒重新评审
                items.value = []
            } else {
                alert('评分标准上传失败：' + (ret.error || '未知错误'))
            }
        } catch (e) {
            alert('评分标准上传失败')
        }
    }

    const saveData = async () => {
        try {
            const res = await fetch('/api/save', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(items.value)
            })
            const ret = await res.json()
            if (res.ok) {
                alert("✅ 保存成功！\n" + ret.excel_path)
            } else {
                alert("保存失败: " + (ret.error || '未知错误'))
            }
        } catch(e) { alert("保存失败") }
    }

    // 预览逻辑
    const openPreview = (path) => {
        previewUrl.value = `/api/file?path=${encodeURIComponent(path)}`
        const ext = path.split('.').pop().toLowerCase()
        if(['jpg','jpeg','png','gif','webp','bmp','svg'].includes(ext)) {
            previewType.value = 'image'
            previewContent.value = ''
        }
        else if(ext === 'pdf') {
            previewType.value = 'pdf'
            previewContent.value = ''
        }
        else if(['txt','md','csv','json','log'].includes(ext)) {
            previewType.value = 'text'
            previewContent.value = '加载中...'
            fetch(previewUrl.value)
                .then(r => r.text())
                .then(t => previewContent.value = t)
                .catch(() => previewContent.value = '无法读取文本内容')
        }
        else {
            previewType.value = 'other'
            previewContent.value = ''
        }
    }
    const closePreview = () => { previewUrl.value = null; previewContent.value = '' }

    return {
        items, groupedItems, totalScore, selectedItem, 
        previewUrl, previewType, previewContent, showUploadModal, showBatchModal, showSettingsModal, isLoading, progressState,
        fetchData, triggerAI, saveData, openPreview, closePreview, exportExcel,
        criteriaInfo, fetchCriteriaInfo, uploadCriteria,
        taskConfig, fetchTaskConfig, saveTaskConfig, uploadTaskField
    }
}
