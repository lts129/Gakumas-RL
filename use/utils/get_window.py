import ctypes
import ctypes.wintypes
def get_window_physical_rect(window_title):
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception as e:
        print(f"DPI 设置失败: {e}")
    # 2. 查找窗口句柄
    hwnd = ctypes.windll.user32.FindWindowW(None, window_title)
    if not hwnd:
        print(f"未找到窗口: {window_title}")
        return None
    # 3. 准备接收矩形数据的结构
    rect = ctypes.wintypes.RECT()
    # 4. 调用 GetWindowRect 获取物理坐标
    ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))
    # 5. 提取数据
    left = rect.left
    top = rect.top
    right = rect.right
    bottom = rect.bottom
    width = right - left
    height = bottom - top
    return (left, top, right, bottom,width,height)


# 使用示例
# 请确保窗口标题准确
print(get_window_physical_rect("gakumas"))