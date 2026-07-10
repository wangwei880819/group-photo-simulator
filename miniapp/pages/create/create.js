// 创建页 - 核心输入页面（使用 upload-card 和 character-input 组件）
const api = require('../../utils/api');

Page({
  data: {
    description: '',
    sceneImagePath: '',
    sceneImageKey: '',
    characters: [],
    style: '温馨',
    styles: ['温馨', '正式', '活泼', '复古', '自然'],
    resolution: '1024:1024',
    canSubmit: false,
    submitting: false,
  },

  // ===== 描述输入 =====
  onDescriptionInput(e) {
    this.setData({ description: e.detail.value });
    this._checkCanSubmit();
  },

  // ===== 场景图 — 组件事件 =====
  onSceneImageChosen(e) {
    this.setData({ sceneImagePath: e.detail.tempFilePath });
  },

  onSceneImageRemoved() {
    this.setData({ sceneImagePath: '', sceneImageKey: '' });
  },

  // ===== 风格选择 =====
  onSelectStyle(e) {
    this.setData({ style: e.currentTarget.dataset.style });
  },

  // ===== 人物管理 =====
  onAddCharacter() {
    if (this.data.characters.length >= 15) {
      wx.showToast({ title: '最多添加15人', icon: 'none' });
      return;
    }
    const chars = [...this.data.characters];
    chars.push({
      id: `c_${Date.now()}`,
      role: '',
      positionHint: '',
      photoPath: '',
      photoFileKey: '',
      description: '',
    });
    this.setData({ characters: chars });
    this._checkCanSubmit();
  },

  // 人物数据变更（来自 character-input 组件）
  onCharacterChanged(e) {
    const { index, character } = e.detail;
    const chars = [...this.data.characters];
    chars[index] = { ...chars[index], ...character };
    this.setData({ characters: chars });
    this._checkCanSubmit();
  },

  // 人物照片选择（来自 character-input 组件）
  onCharPhotoChosen(e) {
    const { index, tempFilePath } = e.detail;
    const chars = [...this.data.characters];
    chars[index].photoPath = tempFilePath;
    this.setData({ characters: chars });
  },

  // 人物照片移除（来自 character-input 组件）
  onCharPhotoRemoved(e) {
    const { index } = e.detail;
    const chars = [...this.data.characters];
    chars[index].photoPath = '';
    chars[index].photoFileKey = '';
    this.setData({ characters: chars });
  },

  // 人物删除（来自 character-input 组件）
  onCharacterDeleted(e) {
    const { index } = e.detail;
    const chars = [...this.data.characters];
    chars.splice(index, 1);
    this.setData({ characters: chars });
    this._checkCanSubmit();
  },

  // ===== 提交生成 =====
  async onSubmit() {
    if (this.data.submitting) return;
    if (!this._validate()) return;

    this.setData({ submitting: true });
    wx.showLoading({ title: '准备中...', mask: true });

    try {
      // 1. 上传场景图
      let sceneImageKey = '';
      if (this.data.sceneImagePath) {
        const res = await api.uploadFile(this.data.sceneImagePath);
        sceneImageKey = res.file_id;
      }

      // 2. 上传人物照片
      const characters = JSON.parse(JSON.stringify(this.data.characters));
      for (const char of characters) {
        if (char.photoPath) {
          const res = await api.uploadFile(char.photoPath);
          char.photoFileKey = res.file_id;
        }
        delete char.photoPath;
        delete char.id;
      }

      // 3. 提交生成
      const result = await api.submitGenerate({
        description: this.data.description,
        characters: characters,
        sceneImageKey,
        style: this.data.style,
        resolution: this.data.resolution,
      });

      wx.hideLoading();
      wx.navigateTo({
        url: `/pages/generating/generating?taskId=${result.task_id}`,
      });

    } catch (err) {
      wx.hideLoading();
      wx.showModal({
        title: '提交失败',
        content: err.message || '请稍后再试',
        showCancel: false,
      });
    } finally {
      this.setData({ submitting: false });
    }
  },

  // ===== 校验 =====
  _validate() {
    if (!this.data.description.trim() || this.data.description.trim().length < 5) {
      wx.showToast({ title: '请至少输入5个字描述', icon: 'none' });
      return false;
    }
    if (this.data.characters.length === 0) {
      wx.showToast({ title: '请至少添加1个人物', icon: 'none' });
      return false;
    }
    for (const c of this.data.characters) {
      if (!c.role.trim() && !c.description.trim()) {
        wx.showToast({ title: '每个人物至少填写角色名或描述', icon: 'none' });
        return false;
      }
    }
    return true;
  },

  _checkCanSubmit() {
    const valid = this.data.description.trim().length >= 5
      && this.data.characters.length > 0
      && this.data.characters.every(c => c.role.trim() || c.description.trim());
    this.setData({ canSubmit: valid });
  },
});
