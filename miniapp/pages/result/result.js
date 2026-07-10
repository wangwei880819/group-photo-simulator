// 结果页
const api = require('../../utils/api');

Page({
  data: {
    taskId: '',
    imageUrl: '',
    width: 1024,
    height: 1024,
    annotations: null,
    loading: true,
    saving: false,
    showTechniques: true,
    showCharacters: true,
    showScene: true,
  },

  onLoad(options) {
    const taskId = options.taskId;
    if (!taskId) {
      wx.showToast({ title: '参数错误', icon: 'none' });
      return;
    }
    this.setData({ taskId });
    this.loadResult();
  },

  async loadResult() {
    try {
      const data = await api.queryTaskStatus(this.data.taskId);
      if (data.result) {
        this.setData({
          imageUrl: data.result.image_url,
          width: data.result.width,
          height: data.result.height,
          annotations: data.result.annotations,
          loading: false,
        });
      } else if (data.status === 'completed') {
        // 可能刚完成，再试一次
        setTimeout(() => this.loadResult(), 2000);
      }
    } catch (err) {
      this.setData({ loading: false });
      wx.showToast({ title: '加载失败', icon: 'none' });
    }
  },

  onPreviewImage() {
    wx.previewImage({
      urls: [this.data.imageUrl],
      current: this.data.imageUrl,
    });
  },

  async onSave() {
    if (this.data.saving) return;
    this.setData({ saving: true });

    // 先检查权限
    const setting = await wx.getSetting();
    if (!setting.authSetting['scope.writePhotosAlbum']) {
      const authRes = await wx.authorize({ scope: 'scope.writePhotosAlbum' }).catch(() => null);
      if (!authRes) {
        wx.showModal({
          title: '需要相册权限',
          content: '请在设置中允许小程序访问相册',
          confirmText: '去设置',
          success: (res) => {
            if (res.confirm) wx.openSetting();
          },
        });
        this.setData({ saving: false });
        return;
      }
    }

    // 下载图片
    wx.showLoading({ title: '下载中...' });
    wx.downloadFile({
      url: this.data.imageUrl,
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
      complete: () => {
        this.setData({ saving: false });
      },
    });
  },

  onRegenerate() {
    wx.navigateBack();
  },

  toggleSection(e) {
    const section = e.currentTarget.dataset.section;
    this.setData({ [section]: !this.data[section] });
  },
});
