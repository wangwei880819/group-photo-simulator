// components/history-item/history-item.js
// 历史记录列表项组件

Component({
  properties: {
    // 历史记录数据
    item: {
      type: Object,
      value: {
        id: '',
        description: '',
        thumbnailUrl: '',
        resultUrl: '',
        peopleCount: 0,
        style: '',
        createdAt: '',
      },
    },
    // 是否显示删除按钮
    showDelete: {
      type: Boolean,
      value: true,
    },
    // 日期格式
    dateFormat: {
      type: String,
      value: 'YYYY-MM-DD HH:mm',
    },
  },

  data: {
    formattedDate: '',
    displayDesc: '',
  },

  lifetimes: {
    attached() {
      this._formatDisplay();
    },
  },

  observers: {
    'item': function () {
      this._formatDisplay();
    },
  },

  methods: {
    /**
     * 格式化显示数据
     */
    _formatDisplay() {
      const item = this.properties.item || {};

      // 日期格式化
      let formattedDate = '';
      if (item.createdAt) {
        try {
          const d = new Date(item.createdAt);
          const pad = (n) => String(n).padStart(2, '0');
          formattedDate = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
        } catch (e) {
          formattedDate = item.createdAt;
        }
      }

      // 截断描述文字
      let displayDesc = (item.description || '').substring(0, 60);
      if (item.description && item.description.length > 60) {
        displayDesc += '...';
      }

      this.setData({ formattedDate, displayDesc });
    },

    /**
     * 点击整行 → 跳转详情
     */
    onTap() {
      this.triggerEvent('tap', { item: this.properties.item });
    },

    /**
     * 点击删除
     */
    onDelete() {
      this.triggerEvent('delete', { id: this.properties.item.id });
    },

    /**
     * 长按预览
     */
    onLongPress() {
      const url = this.properties.item.resultUrl;
      if (url) {
        wx.previewImage({
          urls: [url],
          current: url,
        });
      }
    },
  },
});
