// 历史记录页（使用 history-item 组件）
const api = require('../../utils/api');

Page({
  data: {
    items: [],
    page: 1,
    pageSize: 20,
    hasMore: true,
    loading: false,
    refreshing: false,
    total: 0,
  },

  onShow() {
    if (this.data.items.length === 0) {
      this.loadHistory(true);
    }
  },

  async loadHistory(reset = false) {
    if (this.data.loading) return;

    const page = reset ? 1 : this.data.page;
    this.setData({ loading: true });

    try {
      const data = await api.getHistory(page, this.data.pageSize);
      const items = reset ? data.items : [...this.data.items, ...data.items];
      this.setData({
        items,
        page: page + 1,
        hasMore: data.has_more,
        total: data.total,
        loading: false,
        refreshing: false,
      });
    } catch (err) {
      this.setData({ loading: false, refreshing: false });
      if (reset) {
        wx.showToast({ title: '加载失败', icon: 'none' });
      }
    }
  },

  onPullDownRefresh() {
    this.setData({ refreshing: true });
    this.loadHistory(true);
    wx.stopPullDownRefresh();
  },

  onReachBottom() {
    if (this.data.hasMore && !this.data.loading) {
      this.loadHistory(false);
    }
  },

  // ===== 组件事件 =====
  onHistoryItemTap(e) {
    const { id } = e.detail.item;
    wx.navigateTo({ url: `/pages/detail/detail?id=${id}` });
  },

  onHistoryItemDelete(e) {
    const id = e.detail.id;
    wx.showModal({
      title: '确认删除',
      content: '删除后无法恢复',
      success: async (res) => {
        if (res.confirm) {
          try {
            await api.deleteHistory(id);
            const items = this.data.items.filter(i => i.id !== id);
            this.setData({ items, total: this.data.total - 1 });
            wx.showToast({ title: '已删除', icon: 'success' });
          } catch (err) {
            wx.showToast({ title: '删除失败', icon: 'none' });
          }
        }
      },
    });
  },
});
