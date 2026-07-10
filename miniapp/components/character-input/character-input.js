// components/character-input/character-input.js
// 人物信息输入卡片组件

Component({
  properties: {
    // 人物数据对象
    character: {
      type: Object,
      value: {
        id: '',
        role: '',
        positionHint: '',
        description: '',
        photoPath: '',
      },
    },
    // 编号
    index: {
      type: Number,
      value: 0,
    },
    // 总数（用于显示 "第 2/5 人" 等）
    total: {
      type: Number,
      value: 0,
    },
    // 是否可删除
    showDelete: {
      type: Boolean,
      value: true,
    },
    // 是否可编辑
    editable: {
      type: Boolean,
      value: true,
    },
  },

  data: {
    // 本地副本，避免直接修改 properties
    role: '',
    positionHint: '',
    description: '',
    photoPath: '',
  },

  lifetimes: {
    attached() {
      this._syncFromProps();
    },
  },

  observers: {
    'character': function () {
      this._syncFromProps();
    },
  },

  methods: {
    /**
     * 从 properties 同步到 data
     */
    _syncFromProps() {
      const c = this.properties.character || {};
      this.setData({
        role: c.role || '',
        positionHint: c.positionHint || '',
        description: c.description || '',
        photoPath: c.photoPath || '',
      });
    },

    /**
     * 收集当前编辑数据到对象
     */
    _collectData() {
      return {
        id: this.properties.character?.id || '',
        role: this.data.role,
        positionHint: this.data.positionHint,
        description: this.data.description,
        photoPath: this.data.photoPath,
      };
    },

    /**
     * 通知父组件数据变化
     */
    _notifyChange() {
      this.triggerEvent('change', {
        index: this.properties.index,
        character: this._collectData(),
      });
    },

    // --- 输入事件 ---
    onRoleInput(e) {
      this.setData({ role: e.detail.value });
      this._notifyChange();
    },

    onPositionInput(e) {
      this.setData({ positionHint: e.detail.value });
      this._notifyChange();
    },

    onDescInput(e) {
      this.setData({ description: e.detail.value });
      this._notifyChange();
    },

    // --- 照片事件 ---
    onChoosePhoto() {
      if (!this.properties.editable) return;

      const that = this;
      wx.chooseMedia({
        count: 1,
        mediaType: ['image'],
        sourceType: ['album', 'camera'],
        sizeType: ['compressed'],
        success(res) {
          const tempFilePath = res.tempFiles[0].tempFilePath;
          that.setData({ photoPath: tempFilePath });
          that._notifyChange();
          that.triggerEvent('photoChoose', {
            index: that.properties.index,
            tempFilePath,
          });
        },
      });
    },

    onRemovePhoto() {
      this.setData({ photoPath: '' });
      this._notifyChange();
      this.triggerEvent('photoRemove', { index: this.properties.index });
    },

    onPreviewPhoto() {
      if (!this.data.photoPath) return;
      wx.previewImage({
        urls: [this.data.photoPath],
        current: this.data.photoPath,
      });
    },

    // --- 操作事件 ---
    onDelete() {
      this.triggerEvent('delete', { index: this.properties.index });
    },
  },
});
