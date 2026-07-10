// components/upload-card/upload-card.js
// 通用图片上传卡片组件：支持场景图/人物照片上传

Component({
  properties: {
    // 已选择的图片路径
    imagePath: {
      type: String,
      value: '',
    },
    // 标签文字
    label: {
      type: String,
      value: '上传图片',
    },
    // 占位提示
    hint: {
      type: String,
      value: '点击上传',
    },
    // 上传图标文字
    icon: {
      type: String,
      value: '+',
    },
    // 预览图模式
    imageMode: {
      type: String,
      value: 'aspectFill',
    },
    // 是否仅允许拍照（false 则同时支持相册）
    cameraOnly: {
      type: Boolean,
      value: false,
    },
    // 最大上传数量
    maxCount: {
      type: Number,
      value: 1,
    },
    // 是否禁用
    disabled: {
      type: Boolean,
      value: false,
    },
    // 自定义样式类
    customClass: {
      type: String,
      value: '',
    },
  },

  data: {
    isPreview: false,
  },

  observers: {
    'imagePath': function (path) {
      this.setData({ isPreview: !!path });
    },
  },

  methods: {
    /**
     * 点击上传区 — 调起系统选择器
     */
    onChoose() {
      if (this.data.disabled) return;

      const that = this;
      wx.chooseMedia({
        count: this.data.maxCount,
        mediaType: ['image'],
        sourceType: this.data.cameraOnly ? ['camera'] : ['album', 'camera'],
        sizeType: ['compressed'],
        success(res) {
          const tempFilePath = res.tempFiles[0].tempFilePath;
          that.setData({ imagePath: tempFilePath, isPreview: true });
          that.triggerEvent('choose', { tempFilePath });
        },
        fail(err) {
          if (err.errMsg.indexOf('cancel') === -1) {
            wx.showToast({ title: '选择图片失败', icon: 'none' });
          }
        },
      });
    },

    /**
     * 点击移除按钮
     */
    onRemove() {
      this.setData({ imagePath: '', isPreview: false });
      this.triggerEvent('remove');
    },

    /**
     * 点击预览大图
     */
    onPreview() {
      if (!this.data.imagePath) return;
      wx.previewImage({
        urls: [this.data.imagePath],
        current: this.data.imagePath,
      });
    },
  },
});
