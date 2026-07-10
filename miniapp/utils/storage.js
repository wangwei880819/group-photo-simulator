// 本地存储工具
function get(key, defaultValue = null) {
  try {
    const value = wx.getStorageSync(key);
    return value !== '' ? value : defaultValue;
  } catch (e) {
    return defaultValue;
  }
}

function set(key, value) {
  try {
    wx.setStorageSync(key, value);
  } catch (e) {}
}

function remove(key) {
  try {
    wx.removeStorageSync(key);
  } catch (e) {}
}

module.exports = { get, set, remove };
