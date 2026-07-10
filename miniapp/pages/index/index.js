// 首页
Page({
  data: {
    features: [
      { icon: '📝', title: '智能描述', desc: '输入场景和人物关系，AI自动优化拍照方案' },
      { icon: '🎨', title: 'AI生图', desc: '高质量模拟多人大合照，真实自然' },
      { icon: '📋', title: '技巧标注', desc: '自动标注拍照技巧，随手学到拍照知识' },
    ],
    currentFeature: 0,
  },

  onLoad() {
    // 获取随机小贴士
    const api = require('../../utils/api');
    api.getRandomTip().then(tip => {
      this.setData({ dailyTip: tip.tip });
    }).catch(() => {});
  },

  onSwiperChange(e) {
    this.setData({ currentFeature: e.detail.current });
  },

  goCreate() {
    wx.switchTab({ url: '/pages/create/create' });
  },

  goHistory() {
    wx.switchTab({ url: '/pages/history/history' });
  },
});
