import sys
import serial

from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QComboBox, QPushButton,
    QTextEdit, QGridLayout, QMessageBox
)

from modbus_tk import modbus_rtu
from modbus_tk import defines as cst
from serial.tools import list_ports


class ModbusWindow(QWidget):

    def __init__(self):
        super().__init__()

        self.master = None
        self.init_ui()
        self.refresh_ports()

    def init_ui(self):
        self.setWindowTitle("Modbus RTU 配置软件")
        self.resize(650, 420)

        self.port_box = QComboBox()

        self.baud_box = QComboBox()
        self.baud_box.addItems([
            "9600", "19200", "38400", "57600", "115200"
        ])
        self.baud_box.setCurrentText("9600")

        self.parity_box = QComboBox()
        self.parity_box.addItems(["无校验", "偶校验", "奇校验"])

        self.slave_box = QComboBox()
        self.slave_box.addItems([str(i) for i in range(1, 248)])
        self.slave_box.setCurrentText("1")

        self.refresh_button = QPushButton("刷新串口")
        self.connect_button = QPushButton("连接")
        self.command1_button = QPushButton("发送指令 1")
        self.command2_button = QPushButton("发送指令 2")
        self.command3_button = QPushButton("发送指令 3")

        self.log_edit = QTextEdit()
        self.log_edit.setReadOnly(True)

        layout = QGridLayout(self)

        layout.addWidget(QLabel("串口："), 0, 0)
        layout.addWidget(self.port_box, 0, 1)
        layout.addWidget(self.refresh_button, 0, 2)

        layout.addWidget(QLabel("波特率："), 1, 0)
        layout.addWidget(self.baud_box, 1, 1)

        layout.addWidget(QLabel("校验位："), 2, 0)
        layout.addWidget(self.parity_box, 2, 1)

        layout.addWidget(QLabel("从站地址："), 3, 0)
        layout.addWidget(self.slave_box, 3, 1)
        layout.addWidget(self.connect_button, 3, 2)

        layout.addWidget(self.command1_button, 4, 0)
        layout.addWidget(self.command2_button, 4, 1)
        layout.addWidget(self.command3_button, 4, 2)

        layout.addWidget(QLabel("通信日志："), 5, 0)
        layout.addWidget(self.log_edit, 6, 0, 1, 3)

        self.refresh_button.clicked.connect(self.refresh_ports)
        self.connect_button.clicked.connect(self.toggle_connection)
        self.command1_button.clicked.connect(self.send_command_1)
        self.command2_button.clicked.connect(self.send_command_2)
        self.command3_button.clicked.connect(self.send_command_3)

        self.set_command_buttons_enabled(False)

    def refresh_ports(self):
        current_port = self.port_box.currentText()

        self.port_box.clear()
        ports = [port.device for port in list_ports.comports()]
        self.port_box.addItems(ports)

        if current_port in ports:
            self.port_box.setCurrentText(current_port)

        self.write_log("检测到串口：{}".format(
            ", ".join(ports) if ports else "无"
        ))

    def toggle_connection(self):
        if self.master is None:
            self.connect_modbus()
        else:
            self.disconnect_modbus()

    def connect_modbus(self):
        port = self.port_box.currentText()

        if not port:
            QMessageBox.warning(self, "提示", "没有检测到可用串口")
            return

        baudrate = int(self.baud_box.currentText())

        parity_map = {
            "无校验": serial.PARITY_NONE,
            "偶校验": serial.PARITY_EVEN,
            "奇校验": serial.PARITY_ODD
        }
        parity = parity_map[self.parity_box.currentText()]

        try:
            serial_port = serial.Serial(
                port=port,
                baudrate=baudrate,
                bytesize=serial.EIGHTBITS,
                parity=parity,
                stopbits=serial.STOPBITS_ONE,
                timeout=1.0
            )

            self.master = modbus_rtu.RtuMaster(serial_port)
            self.master.set_timeout(1.0)
            self.master.set_verbose(True)

            self.connect_button.setText("断开")
            self.set_command_buttons_enabled(True)

            self.port_box.setEnabled(False)
            self.baud_box.setEnabled(False)
            self.parity_box.setEnabled(False)

            self.write_log(
                "连接成功：{}，{} bps，从站地址 {}".format(
                    port,
                    baudrate,
                    self.slave_box.currentText()
                )
            )

        except Exception as error:
            self.master = None
            QMessageBox.critical(self, "连接失败", str(error))
            self.write_log("连接失败：{}".format(error))

    def disconnect_modbus(self):
        try:
            if self.master is not None:
                self.master.close()
        except Exception as error:
            self.write_log("关闭串口异常：{}".format(error))
        finally:
            self.master = None

        self.connect_button.setText("连接")
        self.set_command_buttons_enabled(False)

        self.port_box.setEnabled(True)
        self.baud_box.setEnabled(True)
        self.parity_box.setEnabled(True)

        self.write_log("串口已断开")

    def send_command_1(self):
        # 示例：功能码 06，向寄存器地址 0 写入数值 1
        self.write_single_register(
            register_address=0,
            value=1,
            command_name="指令 1"
        )

    def send_command_2(self):
        # 示例：功能码 06，向寄存器地址 0 写入数值 0
        self.write_single_register(
            register_address=0,
            value=0,
            command_name="指令 2"
        )

    def send_command_3(self):
        # 示例：功能码 03，从寄存器地址 0 开始读取 2 个寄存器
        self.read_holding_registers(
            start_address=0,
            quantity=2,
            command_name="指令 3"
        )

    def write_single_register(self, register_address, value, command_name):
        if self.master is None:
            QMessageBox.warning(self, "提示", "请先连接串口")
            return

        slave_id = int(self.slave_box.currentText())

        try:
            result = self.master.execute(
                slave_id,
                cst.WRITE_SINGLE_REGISTER,
                register_address,
                output_value=value
            )

            self.write_log(
                "{}发送成功：从站={}，寄存器={}，写入值={}，返回={}".format(
                    command_name,
                    slave_id,
                    register_address,
                    value,
                    result
                )
            )

        except Exception as error:
            self.write_log("{}发送失败：{}".format(command_name, error))
            QMessageBox.critical(self, "通信失败", str(error))

    def read_holding_registers(
            self, start_address, quantity, command_name):

        if self.master is None:
            QMessageBox.warning(self, "提示", "请先连接串口")
            return

        slave_id = int(self.slave_box.currentText())

        try:
            result = self.master.execute(
                slave_id,
                cst.READ_HOLDING_REGISTERS,
                start_address,
                quantity
            )

            self.write_log(
                "{}读取成功：从站={}，起始地址={}，数据={}".format(
                    command_name,
                    slave_id,
                    start_address,
                    result
                )
            )

        except Exception as error:
            self.write_log("{}读取失败：{}".format(command_name, error))
            QMessageBox.critical(self, "通信失败", str(error))

    def set_command_buttons_enabled(self, enabled):
        self.command1_button.setEnabled(enabled)
        self.command2_button.setEnabled(enabled)
        self.command3_button.setEnabled(enabled)

    def write_log(self, text):
        self.log_edit.append(text)

    def closeEvent(self, event):
        self.disconnect_modbus()
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ModbusWindow()
    window.show()
    sys.exit(app.exec_())