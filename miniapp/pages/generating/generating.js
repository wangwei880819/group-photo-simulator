// 生成等待页
const api = require('../../utils/api');

Page({
  data: {
    taskId: '',
    status: 'submitted',
    progress: 0,
    currentStep: 'preparing',
    stepDescription: '正在准备...',
    tips: '',
    stepList: [
      { key: 'preparing', label: '解析输入', icon: '📋' },
      { key: 'optimizing_prompt', label: '优化拍照描述', icon: '✨' },
      { key: 'generating', label: 'AI生成合照图片', icon: '🎨' },
      { key: 'annotating', label: '图片标注处理', icon: '📝' },
      { key: 'saving', label: '保存结果', icon: '💾' },
    ],
    pollingTimer: null,
  },

  onLoad(options) {
    const taskId = options.taskId;
    if (!taskId) {
      wx.showToast({ title: '参数错误', icon: 'none' });
      setTimeout(() => wx.navigateBack(), 1500);
      return;
    }
    this.setData({ taskId });
    this.startPolling();
  },

  onUnload() {
    if (this.data.pollingTimer) {
      clearInterval(this.data.pollingTimer);
    }
  },

  startPolling() {
    this.queryStatus();
    this.data.pollingTimer = setInterval(() => {
      this.queryStatus();
    }, 3000);
  },

  async queryStatus() {
    try {
      const data = await api.queryTaskStatus(this.data.taskId);

      this.setData({
        status: data.status,
        progress: data.progress,
        currentStep: data.current_step,
        stepDescription: data.step_description,
        tips: data.tips || this.data.tips,
      });

      if (data.status === 'completed') {
        clearInterval(this.data.pollingTimer);
        // 跳转到结果页
        setTimeout(() => {
          wx.redirectTo({
            url: `/pages/result/result?taskId=${this.data.taskId}`,
          });
        }, 500);
      } else if (data.status === 'failed') {
        clearInterval(this.data.pollingTimer);
        wx.showModal({
          title: '生成失败',
          content: data.error_message || '请稍后重试',
          showCancel: false,
          success: () => wx.navigateBack(),
        });
      }
    } catch (err) {
      // 轮询失败不中断
      console.log('轮询异常:', err);
    }
  },

  getStepIndex() {
    const keys = this.data.stepList.map(s => s.key);
    const idx = keys.indexOf(this.data.currentStep);
    return idx >= 0 ? idx : 0;
  },

  onCancel() {
    wx.showModal({
      title: '取消生成',
      content: '确定要取消当前生成任务吗？',
      success: (res) => {
        if (res.confirm) {
          clearInterval(this.data.pollingTimer);
          wx.navigateBack();
        }
      },
    });
  },
});
