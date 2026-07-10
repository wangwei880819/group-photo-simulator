// API 请求封装
const app = getApp();

function getBaseUrl() {
  return app.globalData.apiBaseUrl;
}

function request(url, method = 'GET', data = {}, headers = {}) {
  return new Promise((resolve, reject) => {
    wx.request({
      url: `${getBaseUrl()}${url}`,
      method,
      data,
      header: {
        'Content-Type': 'application/json',
        ...headers,
      },
      success(res) {
        if (res.statusCode === 200 && res.data.code === 0) {
          resolve(res.data.data);
        } else if (res.data.detail) {
          // FastAPI HTTPException 格式
          reject({ code: res.data.detail.code || -1, message: res.data.detail.message || '请求失败' });
        } else {
          reject({ code: res.data.code || -1, message: res.data.message || '请求失败' });
        }
      },
      fail(err) {
        reject({ code: -1, message: '网络请求失败，请检查网络连接', error: err });
      },
    });
  });
}

function uploadFile(filePath) {
  return new Promise((resolve, reject) => {
    wx.uploadFile({
      url: `${getBaseUrl()}/api/v1/upload`,
      filePath,
      name: 'file',
      success(res) {
        try {
          const data = JSON.parse(res.data);
          if (data.code === 0) {
            resolve(data.data);
          } else {
            reject(data);
          }
        } catch (e) {
          reject({ code: -1, message: '上传响应解析失败' });
        }
      },
      fail(err) {
        reject({ code: -1, message: '上传失败', error: err });
      },
    });
  });
}

function submitGenerate(formData) {
  return new Promise((resolve, reject) => {
    wx.request({
      url: `${getBaseUrl()}/api/v1/generate`,
      method: 'POST',
      header: { 'Content-Type': 'application/json' },
      data: {
        description: formData.description,
        characters: JSON.stringify(formData.characters),
        scene_image_key: formData.sceneImageKey || null,
        style: formData.style || '温馨',
        resolution: formData.resolution || '1024:1024',
      },
      success(res) {
        if (res.statusCode === 200 && res.data.code === 0) {
          resolve(res.data.data);
        } else {
          const detail = res.data.detail || {};
          reject({ code: detail.code || -1, message: detail.message || '提交失败' });
        }
      },
      fail(err) {
        reject({ code: -1, message: '网络请求失败', error: err });
      },
    });
  });
}

function queryTaskStatus(taskId) {
  return request(`/api/v1/task/${taskId}/status`);
}

function getHistory(page = 1, pageSize = 20) {
  return request('/api/v1/history', 'GET', { page, page_size: pageSize });
}

function getHistoryDetail(recordId) {
  return request(`/api/v1/history/${recordId}`);
}

function deleteHistory(recordId) {
  return request(`/api/v1/history/${recordId}`, 'DELETE');
}

function getRandomTip() {
  return request('/api/v1/knowledge/tips');
}

module.exports = {
  request,
  uploadFile,
  submitGenerate,
  queryTaskStatus,
  getHistory,
  getHistoryDetail,
  deleteHistory,
  getRandomTip,
};
