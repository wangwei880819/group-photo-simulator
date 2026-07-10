// 详情页
const api = require('../../utils/api');

Page({
  data: {
    id: '',
    detail: null,
    loading: true,
    showTechniques: true,
    showCharacters: true,
  },

  onLoad(options) {
    if (options.id) {
      this.setData({ id: options.id });
      this.loadDetail();
    }
  },

  async loadDetail() {
    try {
      const data = await api.getHistoryDetail(this.data.id);
      this.setData({ detail: data, loading: false });
    } catch (err) {
      this.setData({ loading: false });
      wx.showToast({ title: '加载失败', icon: 'none' });
    }
  },

  onPreviewImage() {
    if (this.data.detail) {
      wx.previewImage({
        urls: [this.data.detail.image_url],
        current: this.data.detail.image_url,
      });
    }
  },

  async onSave() {
    if (!this.data.detail) return;
    const url = this.data.detail.image_url;

    const setting = await wx.getSetting();
    if (!setting.authSetting['scope.writePhotosAlbum']) {
      await wx.authorize({ scope: 'scope.writePhotosAlbum' }).catch(() => {
        wx.showModal({
          title: '需要相册权限',
          content: '请在设置中允许小程序访问相册',
          confirmText: '去设置',
          success: (res) => { if (res.confirm) wx.openSetting(); },
        });
        return;
      });
    }

    wx.showLoading({ title: '下载中...' });
    wx.downloadFile({
      url,
      success: (res) => {
        wx.saveImageToPhotosAlbum({
          filePath: res.tempFilePath,
          success: () => {
            wx.hideLoading();
            wx.showToast({ title: '已保存到相册', icon: 'success' });
          },
          fail: () => {
            wx.hideLoading();
            wx.showToast({ title: '保存失败', icon: 'none' });
          },
        });
      },
      fail: () => {
        wx.hideLoading();
        wx.showToast({ title: '下载失败', icon: 'none' });
      },
    });
  },

  toggleSection(e) {
    const section = e.currentTarget.dataset.section;
    this.setData({ [section]: !this.data[section] });
  },
});
