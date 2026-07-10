// app.js
App({
  onLaunch() {
    // 检查相册权限
    wx.getSetting({
      success: (res) => {
        this.globalData.hasPhotoAuth = !!res.authSetting['scope.writePhotosAlbum'];
      }
    });
  },

  globalData: {
    apiBaseUrl: 'http://localhost:8000',
    hasPhotoAuth: false,
  }
});
