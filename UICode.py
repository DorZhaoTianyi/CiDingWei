import sys
import numpy as np
from PyQt5 import QtWidgets, QtCore, QtGui
from PyQt5.QtSerialPort import QSerialPort, QSerialPortInfo
from PyQt5.QtCore import QIODevice
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from mpl_toolkits.mplot3d import Axes3D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib.patches import Circle  # 添加这行导入
from matplotlib import cm
from matplotlib.colors import LightSource  # 用于光照效果

class CircleArrayCanvas(FigureCanvas):
    def __init__(self, parent=None):
        self.figure = Figure(figsize=(5, 4), dpi=100)
        super().__init__(self.figure)
        self.setParent(parent)
        self.ax = self.figure.add_subplot(111)
        self.pressure_texts = []  # 存储压力值文本对象
        self.circles = []  # 存储圆形对象
        self.init_circle_array()
        
    def init_circle_array(self):
        self.ax.clear()
        self.ax.set_aspect('equal')
        self.ax.set_xlim(-3, 3)
        self.ax.set_ylim(-3, 3.5)
        self.ax.set_title('2D 圆形阵列')
        self.ax.grid(False)
        
        radius = 0.4
        positions = [
            (-2, 2.5), (-2, 0.5), (-2, -1.5),
            (0, 2.5), (0, 0.5), (0, -1.5),
            (2, 2.5), (2, 0.5), (2, -1.5)
        ]
        
        # 清空之前的元素
        for text in self.pressure_texts:
            text.remove()
        for circle in self.circles:
            circle.remove()
        self.pressure_texts = []
        self.circles = []
        
        # 绘制初始圆形
        for i, (x, y) in enumerate(positions):
            # 初始颜色为浅蓝色
            circle = Circle((x, y), radius, color=(173/255, 216/255, 230/255), alpha=0.7)
            self.ax.add_patch(circle)
            self.ax.scatter([x], [y], color='black', s=10)
            self.circles.append(circle)
            
            text = self.ax.text(x, y-0.7, f"P{i//3+1}{i%3+1}: 0", 
                               ha='center', va='top', fontsize=9)
            self.pressure_texts.append(text)
        
        self.draw()
    
    def update_pressure_values(self, pressure_values):
        for i, (text, circle) in enumerate(zip(self.pressure_texts, self.circles)):
            if i >= len(pressure_values):
                continue
                
            value = pressure_values[i]
            # 更新文本显示
            display_value = f"{value:.1f}" if isinstance(value, float) else str(value)
            text.set_text(f"P{i//3+1}{i%3+1}: {display_value}")
            
            # 计算归一化值(0-500映射到0-1)
            normalized = min(max(value / 500.0, 0.0), 1.0)
            
            # 颜色渐变计算
            # 浅蓝色: (173,216,230) -> 深紫色: (128,0,128)
            r = 173 + (128 - 173) * normalized
            g = 216 + (0 - 216) * normalized
            b = 230 + (128 - 230) * normalized
            
            # 转换为0-1范围
            r, g, b = r/255.0, g/255.0, b/255.0
            
            # 更新圆形颜色
            circle.set_color((r, g, b))
        
        self.draw()


    
    def update_pressure_values(self, pressure_values):
        # 更新压力值显示
        for i, text in enumerate(self.pressure_texts):
            if i < len(pressure_values):
                # 格式化显示，保留2位小数或整数
                value = pressure_values[i]
                if isinstance(value, float):
                    display_value = f"{value:.2f}" if not value.is_integer() else f"{int(value)}"
                else:
                    display_value = str(value)
                
                text.set_text(f"P{i//3+1}{i%3+1}: {display_value}")
        
        # 重新绘制
        self.draw()

class Interactive3DCanvas(FigureCanvas):
    def __init__(self, parent=None):
        self.figure = Figure(figsize=(5, 4), dpi=100)
        super().__init__(self.figure)
        self.setParent(parent)
        self.ax = self.figure.add_subplot(111, projection='3d')
        self.cylinders = []  # 存储圆柱体对象
        self.init_3d_plot()
        self.mpl_connect('scroll_event', self.on_scroll)
        
    def init_3d_plot(self):
        self.ax.clear()
        length = 5
        
        # 绘制坐标轴
        self.ax.quiver(0, 0, 0, length, 0, 0, color='r', arrow_length_ratio=0.1)
        self.ax.quiver(0, 0, 0, 0, length, 0, color='g', arrow_length_ratio=0.1)
        self.ax.quiver(0, 0, 0, 0, 0, length, color='b', arrow_length_ratio=0.1)
        
        self.ax.text(length, 0, 0, 'X', color='r')
        self.ax.text(0, length, 0, 'Y', color='g')
        self.ax.text(0, 0, length, 'Z', color='b')
        
        # 设置坐标范围
        self.ax.set_xlim([-length, length])
        self.ax.set_ylim([-length, length])
        self.ax.set_zlim([0, length])  # Z轴从0开始
        
        self.ax.set_xlabel('X轴')
        self.ax.set_ylabel('Y轴')
        self.ax.set_zlabel('Z轴')
        self.ax.set_title('3D圆柱体阵列 (滚轮缩放)')
        
        # 在X-Y平面添加圆柱体阵列
        self.create_3d_cylinder_array()
        self.draw()
    
    def create_3d_cylinder_array(self):
        # 清空之前的圆柱体
        for cyl in self.cylinders:
            if cyl is not None:
                cyl.remove()
        self.cylinders = []
        
        # 颜色映射
        colors = cm.viridis(np.linspace(0, 1, 9))
        
        # 圆柱体位置 (3×3网格)
        positions = [
            (-2, -2), (-2, 0), (-2, 2),  # 第一列 P11-P13
            (0, -2), (0, 0), (0, 2),     # 第二列 P21-P23
            (2, -2), (2, 0), (2, 2)      # 第三列 P31-P33
        ]
        
        # 初始高度为0.1（避免完全看不见）
        heights = [0.1] * 9
        
        # 在X-Y平面绘制圆柱体
        for (x, y), color, height in zip(positions, colors, heights):
            cylinder = self.create_cylinder(x, y, height, color)
            self.cylinders.append(cylinder)
        
        self.draw()
    
    def create_cylinder(self, x, y, height, color):
        """创建单个圆柱体"""
        radius = 0.4
        resolution = 20
        
        # 创建圆柱体的网格
        theta = np.linspace(0, 2*np.pi, resolution)
        z = np.linspace(0, height, 2)
        theta_grid, z_grid = np.meshgrid(theta, z)
        
        # 圆柱体的侧面坐标
        x_side = radius * np.cos(theta_grid) + x
        y_side = radius * np.sin(theta_grid) + y
        z_side = z_grid
        
        # 圆柱体的顶部和底部坐标
        theta_top = np.linspace(0, 2*np.pi, resolution)
        x_top = radius * np.cos(theta_top) + x
        y_top = radius * np.sin(theta_top) + y
        z_top = np.full_like(x_top, height)
        
        x_bottom = radius * np.cos(theta_top) + x
        y_bottom = radius * np.sin(theta_top) + y
        z_bottom = np.zeros_like(x_bottom)
        
        # 组合所有面
        verts = []
        
        # 侧面
        for i in range(resolution-1):
            verts.append([
                [x_side[0,i], y_side[0,i], z_side[0,i]],
                [x_side[0,i+1], y_side[0,i+1], z_side[0,i+1]],
                [x_side[1,i+1], y_side[1,i+1], z_side[1,i+1]],
                [x_side[1,i], y_side[1,i], z_side[1,i]]
            ])
        
        # 顶部
        verts.append(list(zip(x_top, y_top, z_top)))
        
        # 底部
        verts.append(list(zip(x_bottom, y_bottom, z_bottom)))
        
        # 创建3D集合
        cylinder = Poly3DCollection(verts, alpha=0.8)
        cylinder.set_facecolor(color)
        self.ax.add_collection3d(cylinder)
        
        return cylinder
    
    def update_heights(self, pressure_values):
        # 确保有9个压力值
        if len(pressure_values) != 9:
            print(f"错误：需要9个压力值，但得到{len(pressure_values)}个")
            return
        
        print("更新高度，压力值：", pressure_values)  # 调试输出
        
        # 更新圆柱体高度 (压力值/100)
        max_height = 0
        for i, cylinder in enumerate(self.cylinders):
            if i >= len(pressure_values):
                continue
                
            height = (500 - pressure_values[i]) / 100  # 计算高度
            max_height = max(max_height, height)
            
            # 移除旧的圆柱体
            if cylinder is not None:
                cylinder.remove()
            
            # 创建新的圆柱体
            color = cm.viridis(i/8)  # 使用原始颜色
            x, y = self.get_cylinder_position(i)
            new_cylinder = self.create_cylinder(x, y, height, color)
            self.cylinders[i] = new_cylinder
        
        # 自动调整Z轴范围
        self.ax.set_zlim(0, max(5, max_height * 1.2))  # 保持最小高度为5
        
        self.draw()
        print("高度更新完成")  # 调试输出
    
    def get_cylinder_position(self, index):
        """根据索引获取圆柱体位置"""
        positions = [
            (-2, -2), (-2, 0), (-2, 2),
            (0, -2), (0, 0), (0, 2),
            (2, -2), (2, 0), (2, 2)
        ]
        return positions[index]
    
    def on_scroll(self, event):
        # 获取当前视图范围
        xlim = self.ax.get_xlim()
        ylim = self.ax.get_ylim()
        zlim = self.ax.get_zlim()
        
        # 计算缩放因子
        scale_factor = 1.1 if event.step > 0 else 0.9
        
        # 应用缩放
        self.ax.set_xlim([x * scale_factor for x in xlim])
        self.ax.set_ylim([y * scale_factor for y in ylim])
        self.ax.set_zlim([z * scale_factor for z in zlim])
        
        self.draw()

class SerialDebugger(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("串口调试助手")
        self.resize(800, 700)
        
        # 初始化界面
        self.init_ui()
        self.serial = QSerialPort()
        self.serial.readyRead.connect(self.read_serial_data)
        self.pressure_values = [0] * 9  # 存储P11-P33的9个压力值
        self.buffer = bytearray()      # 数据缓冲区
        
    def init_ui(self):
        self.statusBar().showMessage("就绪")
        self.main_widget = QtWidgets.QWidget()
        self.setCentralWidget(self.main_widget)
        
        # 主布局
        self.main_layout = QtWidgets.QHBoxLayout(self.main_widget)
        
        # 左侧布局 - 串口配置区域
        self.left_widget = QtWidgets.QWidget()
        self.left_layout = QtWidgets.QVBoxLayout(self.left_widget)
        self.left_layout.setContentsMargins(10, 10, 10, 10)
        self.left_widget.setFixedWidth(350)
        
        # 右侧布局 - 工作区域
        self.right_widget = QtWidgets.QWidget()
        self.right_layout = QtWidgets.QVBoxLayout(self.right_widget)
        self.right_layout.setContentsMargins(10, 10, 10, 10)
        
        # 将左右两侧添加到主布局
        self.main_layout.addWidget(self.left_widget)
        self.main_layout.addWidget(self.right_widget)
        
        # 创建串口配置区域
        self.create_serial_config_group()
        
        # 创建右侧工作区域
        self.create_right_workspace()
    
    def create_right_workspace(self):
        # 上部分 - 2D圆形阵列
        self.create_2d_circle_array()
        
        # 下部分 - 3D坐标系
        self.create_3d_coordinate()
        
        # 添加测试按钮
        test_group = QtWidgets.QGroupBox("测试功能")
        test_layout = QtWidgets.QHBoxLayout()
        test_btn = QtWidgets.QPushButton("测试高度更新")
        test_btn.clicked.connect(self.test_height_update)
        test_layout.addWidget(test_btn)
        test_group.setLayout(test_layout)
        self.right_layout.addWidget(test_group)
    
    def test_height_update(self):
        # 测试用压力值
        test_values = [100*i for i in range(1,10)]  # 100, 200, ..., 900
        print("测试高度更新，使用值：", test_values)
        self.pressure_values = test_values
        self.circle_canvas.update_pressure_values(test_values)
        self.canvas.update_heights(test_values)
    
    def create_2d_circle_array(self):
        circle_group = QtWidgets.QGroupBox("2D 圆形阵列")
        circle_group.setStyleSheet("QGroupBox { font-size: 16px; }")
        
        # 创建圆形阵列画布
        self.circle_canvas = CircleArrayCanvas()
        
        # 添加控制按钮
        control_layout = QtWidgets.QHBoxLayout()
        highlight_btn = QtWidgets.QPushButton("高亮中心圆")
        highlight_btn.clicked.connect(self.highlight_center_circle)
        control_layout.addWidget(highlight_btn)
        
        # 组合布局
        layout = QtWidgets.QVBoxLayout()
        layout.addWidget(self.circle_canvas)
        layout.addLayout(control_layout)
        circle_group.setLayout(layout)
        self.right_layout.addWidget(circle_group)
    
    def highlight_center_circle(self):
        # 高亮2D中心圆
        ax = self.circle_canvas.ax
        for patch in ax.patches:
            if isinstance(patch, Circle) and patch.center == (0, -1):  # 中心圆位置
                patch.set_color('red')
        self.circle_canvas.draw()
        
        # 高亮3D中心圆柱体
        if hasattr(self, 'canvas'):
            # 中心圆柱体是第5个（索引4）
            if len(self.canvas.cylinders) > 4:
                self.canvas.cylinders[4].set_facecolor('red')
                self.canvas.draw()
    
    def create_3d_coordinate(self):
        coord_group = QtWidgets.QGroupBox("3D圆柱体阵列")
        coord_group.setStyleSheet("QGroupBox { font-size: 16px; }")
        
        # 使用自定义的Interactive3DCanvas
        self.canvas = Interactive3DCanvas()
        
        # 添加控制按钮
        control_layout = QtWidgets.QHBoxLayout()
        rotate_x_btn = QtWidgets.QPushButton("绕X轴旋转")
        rotate_x_btn.clicked.connect(lambda: self.rotate_3d_plot('x'))
        rotate_y_btn = QtWidgets.QPushButton("绕Y轴旋转")
        rotate_y_btn.clicked.connect(lambda: self.rotate_3d_plot('y'))
        rotate_z_btn = QtWidgets.QPushButton("绕Z轴旋转")
        rotate_z_btn.clicked.connect(lambda: self.rotate_3d_plot('z'))
        reset_btn = QtWidgets.QPushButton("重置视图")
        reset_btn.clicked.connect(self.reset_3d_view)
        
        control_layout.addWidget(rotate_x_btn)
        control_layout.addWidget(rotate_y_btn)
        control_layout.addWidget(rotate_z_btn)
        control_layout.addWidget(reset_btn)
        
        # 组合布局
        layout = QtWidgets.QVBoxLayout()
        layout.addWidget(self.canvas)
        layout.addLayout(control_layout)
        coord_group.setLayout(layout)
        self.right_layout.addWidget(coord_group)
    
    def read_serial_data(self):
        # 读取所有可用数据
        data = self.serial.readAll()
        self.buffer.extend(data.data())
        print(f"接收到数据，缓冲区长度：{len(self.buffer)}")  # 调试输出
        
        # 持续处理完整的数据帧
        while len(self.buffer) >= 20:
            # 查找帧头0x0A
            start_index = self.buffer.find(0x0A)
            if start_index == -1:
                print("未找到帧头0x0A，清空缓冲区")  # 调试输出
                self.buffer = bytearray()
                return
            
            # 检查是否有完整的数据帧
            if len(self.buffer) - start_index < 20:
                print("数据不完整，保留剩余数据")  # 调试输出
                self.buffer = self.buffer[start_index:]
                return
            
            # 提取完整数据帧
            frame = self.buffer[start_index:start_index+20]
            print(f"完整帧：{frame.hex()}")  # 调试输出
            
            # 检查帧尾0x0B
            if frame[19] == 0x0B:
                print("帧校验成功")  # 调试输出
                # 解析9个压力值
                self.pressure_values = [
                    (frame[1] << 8) | frame[2],   # P11
                    (frame[3] << 8) | frame[4],    # P12
                    (frame[5] << 8) | frame[6],    # P13
                    (frame[7] << 8) | frame[8],    # P21
                    (frame[9] << 8) | frame[10],  # P22
                    (frame[11] << 8) | frame[12], # P23
                    (frame[13] << 8) | frame[14], # P31
                    (frame[15] << 8) | frame[16], # P32
                    (frame[17] << 8) | frame[18]  # P33
                ]
                print("解析的压力值：", self.pressure_values)  # 调试输出
                
                # 更新UI显示
                self.update_pressure_display()
                self.circle_canvas.update_pressure_values(self.pressure_values)
                self.canvas.update_heights(self.pressure_values)
            else:
                print("帧校验失败")  # 调试输出
            
            # 移除已处理的数据
            self.buffer = self.buffer[start_index+20:]
            print(f"处理后缓冲区长度：{len(self.buffer)}")  # 调试输出
    
    def update_pressure_display(self):
        # 在状态栏显示压力值
        pressure_text = " | ".join(f"P{i//3+1}{i%3+1}:{val}" 
                                 for i, val in enumerate(self.pressure_values))
        self.statusBar().showMessage(f"压力值: {pressure_text}", 2000)
    
    def rotate_3d_plot(self, axis):
        if axis == 'x':
            self.canvas.ax.view_init(elev=self.canvas.ax.elev, azim=self.canvas.ax.azim + 30)
        elif axis == 'y':
            self.canvas.ax.view_init(elev=self.canvas.ax.elev + 30, azim=self.canvas.ax.azim)
        elif axis == 'z':
            self.canvas.ax.view_init(elev=self.canvas.ax.elev, azim=self.canvas.ax.azim - 30)
        self.canvas.draw()
    
    def reset_3d_view(self):
        self.canvas.init_3d_plot()
        self.canvas.ax.view_init(elev=30, azim=45)
        self.canvas.draw()
    
    def create_serial_config_group(self):
        group = QtWidgets.QGroupBox("串口配置")
        group.setStyleSheet("QGroupBox { font-size: 16px; }")
        grid = QtWidgets.QGridLayout()
        grid.setSpacing(15)
        
        # 串口号
        self.port_label = QtWidgets.QLabel("串口号:")
        self.port_label.setStyleSheet("font-size: 14px;")
        self.port_combo = QtWidgets.QComboBox()
        self.port_combo.setStyleSheet("font-size: 14px; height: 30px;")
        self.refresh_ports()
        
        # 波特率
        self.baud_label = QtWidgets.QLabel("波特率:")
        self.baud_label.setStyleSheet("font-size: 14px;")
        self.baud_combo = QtWidgets.QComboBox()
        self.baud_combo.setStyleSheet("font-size: 14px; height: 30px;")
        self.baud_combo.addItems(["9600", "19200", "38400", "57600", "115200", "230400", "460800", "921600"])
        self.baud_combo.setCurrentText("115200")
        
        # 数据位
        self.data_bits_label = QtWidgets.QLabel("数据位:")
        self.data_bits_label.setStyleSheet("font-size: 14px;")
        self.data_bits_combo = QtWidgets.QComboBox()
        self.data_bits_combo.setStyleSheet("font-size: 14px; height: 30px;")
        self.data_bits_combo.addItems(["5", "6", "7", "8"])
        self.data_bits_combo.setCurrentText("8")
        
        # 停止位
        self.stop_bits_label = QtWidgets.QLabel("停止位:")
        self.stop_bits_label.setStyleSheet("font-size: 14px;")
        self.stop_bits_combo = QtWidgets.QComboBox()
        self.stop_bits_combo.setStyleSheet("font-size: 14px; height: 30px;")
        self.stop_bits_combo.addItems(["1", "1.5", "2"])
        self.stop_bits_combo.setCurrentText("1")
        
        # 校验位
        self.parity_label = QtWidgets.QLabel("校验位:")
        self.parity_label.setStyleSheet("font-size: 14px;")
        self.parity_combo = QtWidgets.QComboBox()
        self.parity_combo.setStyleSheet("font-size: 14px; height: 30px;")
        self.parity_combo.addItems(["无", "奇校验", "偶校验", "标记", "空格"])
        
        # 流控
        self.flow_control_label = QtWidgets.QLabel("流控:")
        self.flow_control_label.setStyleSheet("font-size: 14px;")
        self.flow_control_combo = QtWidgets.QComboBox()
        self.flow_control_combo.setStyleSheet("font-size: 14px; height: 30px;")
        self.flow_control_combo.addItems(["无", "RTS/CTS", "XON/XOFF"])
        
        # 刷新按钮
        self.refresh_button = QtWidgets.QPushButton("刷新串口列表")
        self.refresh_button.setStyleSheet("""
            QPushButton {
                padding: 8px;
                font-size: 14px;
                background-color: #2196F3;
                color: white;
                border: none;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #0b7dda;
            }
        """)
        self.refresh_button.clicked.connect(self.refresh_ports)
        
        # 打开/关闭按钮
        self.open_button = QtWidgets.QPushButton("打开串口")
        self.open_button.setStyleSheet("""
            QPushButton {
                padding: 8px;
                font-size: 14px;
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        self.open_button.clicked.connect(self.toggle_serial)
        
        # 布局调整
        grid.addWidget(self.port_label, 0, 0)
        grid.addWidget(self.port_combo, 0, 1)
        grid.addWidget(self.baud_label, 1, 0)
        grid.addWidget(self.baud_combo, 1, 1)
        grid.addWidget(self.data_bits_label, 2, 0)
        grid.addWidget(self.data_bits_combo, 2, 1)
        grid.addWidget(self.stop_bits_label, 3, 0)
        grid.addWidget(self.stop_bits_combo, 3, 1)
        grid.addWidget(self.parity_label, 4, 0)
        grid.addWidget(self.parity_combo, 4, 1)
        grid.addWidget(self.flow_control_label, 5, 0)
        grid.addWidget(self.flow_control_combo, 5, 1)
        grid.addWidget(self.refresh_button, 6, 0, 1, 2)
        grid.addWidget(self.open_button, 7, 0, 1, 2)
        
        group.setLayout(grid)
        self.left_layout.addWidget(group)
        self.left_layout.addStretch()
    
    def refresh_ports(self):
        self.port_combo.clear()
        ports = QSerialPortInfo.availablePorts()
        for port in ports:
            self.port_combo.addItem(port.portName(), port)
        if not ports:
            self.port_combo.addItem("无可用串口")
        self.statusBar().showMessage("串口列表已刷新", 2000)
    
    def toggle_serial(self):
        if self.serial.isOpen():
            self.serial.close()
            self.open_button.setText("打开串口")
            self.open_button.setStyleSheet("""
                QPushButton {
                    padding: 8px;
                    font-size: 14px;
                    background-color: #4CAF50;
                    color: white;
                    border: none;
                    border-radius: 4px;
                }
                QPushButton:hover {
                    background-color: #45a049;
                }
            """)
            self.statusBar().showMessage("串口已关闭", 2000)
        else:
            port_info = self.port_combo.currentData()
            if not port_info:
                self.statusBar().showMessage("没有可用的串口", 2000)
                return
                
            self.serial.setPort(port_info)
            self.serial.setBaudRate(int(self.baud_combo.currentText()))
            
            # 设置数据位
            data_bits = {
                "5": QSerialPort.Data5,
                "6": QSerialPort.Data6,
                "7": QSerialPort.Data7,
                "8": QSerialPort.Data8
            }
            self.serial.setDataBits(data_bits[self.data_bits_combo.currentText()])
            
            # 设置停止位
            stop_bits = {
                "1": QSerialPort.OneStop,
                "1.5": QSerialPort.OneAndHalfStop,
                "2": QSerialPort.TwoStop
            }
            self.serial.setStopBits(stop_bits[self.stop_bits_combo.currentText()])
            
            # 设置校验位
            parity = {
                "无": QSerialPort.NoParity,
                "奇校验": QSerialPort.OddParity,
                "偶校验": QSerialPort.EvenParity,
                "标记": QSerialPort.MarkParity,
                "空格": QSerialPort.SpaceParity
            }
            self.serial.setParity(parity[self.parity_combo.currentText()])
            
            # 设置流控
            flow_control = {
                "无": QSerialPort.NoFlowControl,
                "RTS/CTS": QSerialPort.HardwareControl,
                "XON/XOFF": QSerialPort.SoftwareControl
            }
            self.serial.setFlowControl(flow_control[self.flow_control_combo.currentText()])
            
            if self.serial.open(QIODevice.ReadWrite):
                self.open_button.setText("关闭串口")
                self.open_button.setStyleSheet("""
                    QPushButton {
                        padding: 8px;
                        font-size: 14px;
                        background-color: #f44336;
                        color: white;
                        border: none;
                        border-radius: 4px;
                    }
                    QPushButton:hover {
                        background-color: #d32f2f;
                    }
                """)
                self.statusBar().showMessage(f"已连接 {port_info.portName()}", 2000)
            else:
                self.statusBar().showMessage(f"无法打开串口: {self.serial.errorString()}", 2000)

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = SerialDebugger()
    window.show()
    sys.exit(app.exec_())