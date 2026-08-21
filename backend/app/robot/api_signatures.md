# Fairino SDK — API İmza Özeti (`Robot.py`)

> **Otomatik üretilmiştir — elle düzenlemeyin.**
> Yeniden üretmek için: `cd backend && python -m app.robot.extract_signatures`

- Kaynak satır sayısı: **14404**
- Sınıf: **8** · Metot: **517** · Modül seviyesi fonksiyon: **2**

Çağrı sözleşmesi (SDK örneklerinden doğrulanmıştır):

- Bağlantı: `robot = Robot.RPC("192.168.58.2")`; kontrol: `robot.is_conect`.
- **Komut** metodları tek bir `int` hata kodu döner → `0` başarı.
- **Sorgu** metodları `(error_code, data)` tuple döner.

## Modül seviyesi fonksiyonlar

| Satır | İmza | Açıklama |
|---|---|---|
| 182 | `calculate_file_md5(file_path)` |  |
| 192 | `xmlrpc_timeout(func)` |  |

## Sınıflar

### `class ROBOT_AUX_STATE(Structure)` — satır 20

Sınıf sabitleri: `_pack_ = 1`, `_fields_ = [('servoId', c_uint8), ('servoErrCode', c_int), ('servoState', c_int), ('servoPos', c_double), ('servoVel', c_float), ('servoTorque', c_float)]`

_(genel metot yok)_

### `class EXT_AXIS_STATUS(Structure)` — satır 31

Sınıf sabitleri: `_pack_ = 1`, `_fields_ = [('pos', c_double), ('vel', c_double), ('errorCode', c_int), ('ready', c_uint8), ('inPos', c_uint8), ('alarm', c_uint8), ('flerr', c_uint8), ('nlimit', c_uint8), ('pLimit', c_uint8), ('mdbsOffLine', c_uint8), ('mdbsTimeout', c_uint8), ('homingStatus', c_uint8)]`

_(genel metot yok)_

### `class WELDING_BREAKOFF_STATE(Structure)` — satır 48

Sınıf sabitleri: `_pack_ = 1`, `_fields_ = [('breakOffState', ctypes.c_uint8), ('weldArcState', ctypes.c_uint8)]`

_(genel metot yok)_

### `class RobotStatePkg(Structure)` — satır 58

Sınıf sabitleri: `_pack_ = 1`, `_fields_ = [('frame_head', ctypes.c_uint16), ('frame_cnt', ctypes.c_uint8), ('data_len', ctypes.c_uint16), ('program_state', ctypes.c_uint8), ('robot_state', ctypes.c_uint8), ('main_code', ctypes.c_int), ('sub_code', ctypes.c_int), ('robot_mode', ctypes.c_uint8), ('jt_cur_pos', ctypes.c_double * 6), ('tl_cur_pos', ctypes.c_double * 6), ('flange_cur_pos', ctypes.c_double * 6), ('actual_qd', ctypes.c_double * 6), ('actual_qdd', ctypes.c_double * 6), ('target_TCP_CmpSpeed', ctypes.c_double * 2), ('target_TCP_Speed', ctypes.c_double * 6), ('actual_TCP_CmpSpeed', ctypes.c_double * 2), ('actual_TCP_Speed', ctypes.c_double * 6), ('jt_cur_tor', ctypes.c_double * 6), ('tool', ctypes.c_int), ('user', ctypes.c_int), ('cl_dgt_output_h', ctypes.c_uint8), ('cl_dgt_output_l', ctypes.c_uint8), ('tl_dgt_output_l', ctypes.c_uint8), ('cl_dgt_input_h', ctypes.c_uint8), ('cl_dgt_input_l', ctypes.c_uint8), ('tl_dgt_input_l', ctypes.c_uint8), ('cl_analog_input', ctypes.c_uint16 * 2), ('tl_anglog_input', ctypes.c_uint16), ('ft_sensor_raw_data', ctypes.c_double * 6), ('ft_sensor_data', ctypes.c_double * 6), ('ft_sensor_active', ctypes.c_uint8), ('EmergencyStop', ctypes.c_uint8), ('motion_done', ctypes.c_int), ('gripper_motiondone', ctypes.c_uint8), ('mc_queue_len', ctypes.c_int), ('collisionState', ctypes.c_uint8), ('trajectory_pnum', ctypes.c_int), ('safety_stop0_state', ctypes.c_uint8), ('safety_stop1_state', ctypes.c_uint8), ('gripper_fault_id', ctypes.c_uint8), ('gripper_fault', ctypes.c_uint16), ('gripper_active', ctypes.c_uint16), ('gripper_position', ctypes.c_uint8), ('gripper_speed', ctypes.c_int8), ('gripper_current', ctypes.c_int8), ('gripper_tmp', ctypes.c_int), ('gripper_voltage', ctypes.c_int), ('auxState', ROBOT_AUX_STATE), ('extAxisStatus', EXT_AXIS_STATUS * 4), ('extDIState', ctypes.c_uint16 * 8), ('extDOState', ctypes.c_uint16 * 8), ('extAIState', ctypes.c_uint16 * 4), ('extAOState', ctypes.c_uint16 * 4), ('rbtEnableState', ctypes.c_int), ('jointDriverTorque', ctypes.c_double * 6), ('jointDriverTemperature', ctypes.c_double * 6), ('year', ctypes.c_uint16), ('mouth', ctypes.c_uint8), ('day', ctypes.c_uint8), ('hour', ctypes.c_uint8), ('minute', ctypes.c_uint8), ('second', ctypes.c_uint8), ('millisecond', ctypes.c_uint16), ('softwareUpgradeState', ctypes.c_int), ('endLuaErrCode', ctypes.c_uint16), ('cl_analog_output', ctypes.c_uint16 * 2), ('tl_analog_output', ctypes.c_uint16), ('gripperRotNum', ctypes.c_float), ('gripperRotSpeed', ctypes.c_uint8), ('gripperRotTorque', ctypes.c_uint8), ('weldingBreakOffState', WELDING_BREAKOFF_STATE), ('jt_tgt_tor', ctypes.c_double * 6), ('smartToolState', ctypes.c_int), ('wideVoltageCtrlBoxTemp', ctypes.c_float), ('wideVoltageCtrlBoxFanCurrent', ctypes.c_uint16), ('toolCoord', ctypes.c_double * 6), ('wobjCoord', ctypes.c_double * 6), ('extoolCoord', ctypes.c_double * 6), ('exAxisCoord', ctypes.c_double * 6), ('load', ctypes.c_double), ('loadCog', ctypes.c_double * 3), ('lastServoTarget', ctypes.c_double * 6), ('servoJCmdNum', ctypes.c_int), ('check_sum', ctypes.c_uint16)]`

_(genel metot yok)_

### `class BufferedFileHandler(RotatingFileHandler)` — satır 147

2 metot:

| Satır | İmza | Açıklama |
|---|---|---|
| 148 | `__init__(self, filename, mode='a', maxBytes=0, backupCount=0, encoding=None, delay=False)` |  |
| 152 | `emit(self, record)` |  |

### `class LogWriterThread(threading.Thread)` — satır 165

2 metot:

| Satır | İmza | Açıklama |
|---|---|---|
| 166 | `__init__(self, queue, log_handler)` |  |
| 172 | `run(self)` |  |

### `class RobotError` — satır 204

Sınıf sabitleri: `ERR_SUCCESS = 0`

_(genel metot yok)_

### `class RPC` — satır 226

Sınıf sabitleri: `ip_address = '192.168.58.2'`, `logger = None`, `logging_thread = None`, `is_conect = True`, `ROBOT_REALTIME_PORT = 20004`, `SDK_state = True`, `sock_cli_state_state = False`, `closeRPC_state = False`, `reconnect_lock = False`, `reconnect_flag = False`

513 metot:

| Satır | İmza | Açıklama |
|---|---|---|
| 247 | `__init__(self, ip='192.168.58.2')` |  |
| 286 | `connect_to_robot(self)` | 连接到机器人的实时端口 |
| 304 | `reconnect(self)` | 自动重连 |
| 373 | `robot_state_routine_thread_old(self)` | 处理机器人状态数据包的线程例程 |
| 467 | `robot_state_routine_thread(self)` | 处理机器人状态数据包的线程例程 |
| 574 | `robot_state_routine_thread_new(self)` | 处理机器人状态数据包的线程例程 |
| 718 | `setup_logging(self, output_model=1, file_path='', file_num=5)` | 用于处理日志 |
| 758 | `start_logging_thread(self, log_handler)` | 创建线程进行日志存储 |
| 764 | `join_logging_thread(self)` | 通知日志线程停止 |
| 770 | `__del__(self)` | 垃圾回收器，类似于析构 |
| 774 | `set_log_level(self, lvl)` | 设置日志记录等级 |
| 781 | `log_call(func)` | 记录函数调用的日志操作 |
| 809 | `log_debug(self, message)` | 用于记录debug等级日志 |
| 814 | `log_info(self, message)` | 用于记录info等级日志 |
| 819 | `log_warning(self, message)` | 用于记录warning等级日志 |
| 824 | `log_error(self, message)` | 用于记录errror等级日志 |
| 829 | `send_message(self, message)` | 创建tcp连接发送消息 |
| 863 | `GetSafetyCode(self)` | 安全代码获取 |
| 881 | `GetSDKVersion(self)` | 查询 SDK 版本号 |
| 895 | `GetControllerIP(self)` | 查询控制器 IP |
| 919 | `Mode(self, state)` | 控制机器人手自动模式切换 |
| 943 | `DragTeachSwitch(self, state)` | 控制机器人进入或退出拖动示教模式 |
| 965 | `IsInDragTeach(self)` | 查询机器人是否处于拖动示教模式 |
| 989 | `RobotEnable(self, state)` | 控制机器人上使能或下使能 |
| 1019 | `StartJOG(self, ref, nb, dir, max_dis, vel=20.0, acc=100.0)` | jog点动 |
| 1047 | `StopJOG(self, ref)` | jog 点动减速停止 |
| 1068 | `ImmStopJOG(self)` | jog 点动立即停止 |
| 1098 | `MoveJ(self, joint_pos, tool, user, desc_pos=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0], vel=20.0, acc=0.0, ovl=100.0, exaxis_pos=[0.0, 0.0, 0.0, 0.0], blendT=-1.0, offset_flag=0, offset_pos=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0])` | 关节空间运动(自动正/逆运动学计算) |
| 1157 | `MoveL(self, desc_pos, tool, user, joint_pos=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0], vel=20.0, acc=0.0, ovl=100.0, blendR=-1.0, blendMode=0, exaxis_pos=[0.0, 0.0, 0.0, 0.0], search=0, offset_flag=0, offset_pos=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0], config=-1, velAccParamMode=0, overSpeedStrategy=0, speedPercent=10)` | 笛卡尔空间直线运动(自动正/逆运动学计算) |
| 1238 | `MoveC(self, desc_pos_p, tool_p, user_p, desc_pos_t, tool_t, user_t, joint_pos_p=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0], joint_pos_t=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0], vel_p=20.0, acc_p=100.0, exaxis_pos_p=[0.0, 0.0, 0.0, 0.0], offset_flag_p=0, offset_pos_p=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0], vel_t=20.0, acc_t=100.0, exaxis_pos_t=[0.0, 0.0, 0.0, 0.0], offset_flag_t=0, offset_pos_t=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0], ovl=100.0, blendR=-1.0, config=-1, velAccParamMode=0)` | 笛卡尔空间圆弧运动(自动正/逆运动学计算) |
| 1330 | `Circle(self, desc_pos_p, tool_p, user_p, desc_pos_t, tool_t, user_t, joint_pos_p=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0], joint_pos_t=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0], vel_p=20.0, acc_p=0.0, exaxis_pos_p=[0.0, 0.0, 0.0, 0.0], vel_t=20.0, acc_t=0.0, exaxis_pos_t=[0.0, 0.0, 0.0, 0.0], ovl=100.0, offset_flag=0, offset_pos=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0], oacc=100.0, blendR=-1, config=-1, velAccParamMode=0)` | 笛卡尔空间整圆运动(自动正/逆运动学计算) |
| 1474 | `NewSpiral(self, desc_pos, tool, user, param, joint_pos=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0], vel=20.0, acc=0.0, exaxis_pos=[0.0, 0.0, 0.0, 0.0], ovl=100.0, offset_flag=0, offset_pos=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0], config=-1)` | 笛卡尔空间螺旋线运动(自动正/逆运动学计算) |
| 1530 | `ServoMoveStart(self)` | 伺服运动开始，配合ServoJ、ServoCart指令使用 |
| 1550 | `ServoMoveEnd(self)` | 伺服运动结束，配合ServoJ、ServoCart指令使用 |
| 1577 | `ServoJ(self, joint_pos, axisPos, acc=0.0, vel=0.0, cmdT=0.008, filterT=0.0, gain=0.0, id=0)` | 关节空间伺服模式运动 |
| 1614 | `ServoCart(self, mode, desc_pos, pos_gain=[1.0, 1.0, 1.0, 1.0, 1.0, 1.0], acc=0.0, vel=0.0, cmdT=0.008, filterT=0.0, gain=0.0)` | 笛卡尔空间伺服模式运动 |
| 1645 | `ServoJTStart(self)` | 关节扭矩控制开始 |
| 1670 | `ServoJT(self, torque, interval, checkFlag=0, jPowerLimit=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0], jVelLimit=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0])` | 关节扭矩控制 |
| 1699 | `ServoJTEnd(self)` | 关节扭矩控制结束 |
| 1727 | `MoveCart(self, desc_pos, tool, user, vel=20.0, acc=0.0, ovl=100.0, blendT=-1.0, config=-1)` | 笛卡尔空间点到点运动 |
| 1758 | `SplineStart(self)` | 样条运动开始 |
| 1785 | `SplinePTP(self, joint_pos, tool, user, desc_pos=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0], vel=20.0, acc=100.0, ovl=100.0)` | 样条运动 PTP(自动正/逆运动学计算) |
| 1823 | `SplineEnd(self)` | 样条运动结束 |
| 1845 | `NewSplineStart(self, type, averageTime=2000)` | 新样条运动开始 |
| 1877 | `NewSplinePoint(self, desc_pos, tool, user, lastFlag, joint_pos=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0], vel=0.0, acc=0.0, ovl=100.0, blendR=0.0, config=-1)` | 新样条指令点(自动正/逆运动学计算) |
| 1919 | `NewSplineEnd(self)` | 新样条运动结束 |
| 1940 | `StopMotion(self)` | 终止运动 |
| 1961 | `PauseMotion(self)` | 暂停运动 |
| 1976 | `ResumeMotion(self)` | 恢复运动 |
| 1992 | `PointsOffsetEnable(self, flag, offset_pos)` | 点位整体偏移开始 |
| 2015 | `PointsOffsetDisable(self)` | 点位整体偏移结束 |
| 2043 | `SetDO(self, id, status, smooth=0, block=0)` | 设置控制箱数字量输出 |
| 2071 | `SetToolDO(self, id, status, smooth=0, block=0)` | 设置工具数字量输出 |
| 2098 | `SetAO(self, id, value, block=0)` | 设置控制箱模拟量输出 |
| 2124 | `SetToolAO(self, id, value, block=0)` | 设置工具模拟量输出 |
| 2150 | `GetDI(self, id, block=0)` | 获取控制箱数字量输入 |
| 2182 | `GetToolDI(self, id, block=0)` | 获取工具数字量输入 |
| 2210 | `WaitDI(self, id, status, maxtime, opt)` | 等待控制箱数字量输入 |
| 2239 | `WaitMultiDI(self, mode, id, status, maxtime, opt)` | 等待控制箱多路数字量输入 |
| 2268 | `WaitToolDI(self, id, status, maxtime, opt)` | 等待工具数字量输入 |
| 2296 | `GetAI(self, id, block=0)` | 获取控制箱模拟量输入 |
| 2322 | `GetToolAI(self, id, block=0)` | 获取工具模拟量输入 |
| 2343 | `GetAxlePointRecordBtnState(self)` | 获取机器人末端点记录按钮状态 |
| 2372 | `GetToolDO(self)` | 获取机器人末端DO输出状态 |
| 2391 | `GetDO(self)` | 获取机器人控制器DO输出状态 |
| 2414 | `WaitAI(self, id, sign, value, maxtime, opt)` | 等待控制箱模拟量输入 |
| 2444 | `WaitToolAI(self, id, sign, value, maxtime, opt)` | 等待工具模拟量输入 |
| 2474 | `SetSpeed(self, vel)` | 设置全局速度 |
| 2497 | `SetSysVarValue(self, id, value)` | 设置系统变量 |
| 2520 | `SetToolPoint(self, point_num)` | 设置工具参考点-六点法 |
| 2543 | `ComputeTool(self)` | 计算工具坐标系-六点法 |
| 2568 | `SetTcp4RefPoint(self, point_num)` | 设置工具参考点-四点法 |
| 2591 | `ComputeTcp4(self)` | 计算工具坐标系-四点法 |
| 2621 | `SetToolCoord(self, id, t_coord, type, install, toolID, loadNum)` | 设置工具坐标系 |
| 2652 | `SetToolList(self, id, t_coord, type, install, loadNum)` | 设置工具坐标系列表 |
| 2678 | `SetExTCPPoint(self, point_num)` | 设置外部工具参考点-三点法 |
| 2701 | `ComputeExTCF(self)` | 计算外部工具坐标系-三点法 |
| 2728 | `SetExToolCoord(self, id, etcp, etool)` | 设置外部工具坐标系 |
| 2754 | `SetExToolList(self, id, etcp, etool)` | 设置外部工具坐标系列表 |
| 2778 | `SetWObjCoordPoint(self, point_num)` | 设置工件参考点-三点法 |
| 2802 | `ComputeWObjCoord(self, method, refFrame)` | 计算工件坐标系 |
| 2831 | `SetWObjCoord(self, id, coord, refFrame)` | 设置工件坐标系 |
| 2857 | `SetWObjList(self, id, coord, refFrame)` | 设置工件坐标系列表 |
| 2882 | `SetLoadWeight(self, loadNum, weight)` | 设置末端负载重量 |
| 2905 | `SetRobotInstallPos(self, method)` | 设置机器人安装方式-固定安装 |
| 2928 | `SetRobotInstallAngle(self, yangle, zangle)` | 设置机器人安装角度 |
| 2954 | `SetLoadCoord(self, x, y, z, loadNum=0)` | 设置末端负载质心坐标 |
| 2979 | `WaitMs(self, t_ms)` | 等待指定时间 |
| 3007 | `SetAnticollision(self, mode, level, config)` | 设置碰撞等级 |
| 3035 | `SetCollisionStrategy(self, strategy, safeTime=1000, safeDistance=100, safeVel=250, safetyMargin=[10, 10, 10, 10, 10, 10])` | 设置碰撞后策略 |
| 3061 | `SetLimitPositive(self, p_limit)` | 设置正限位 |
| 3083 | `SetLimitNegative(self, n_limit)` | 设置负限位 |
| 3105 | `ResetAllError(self)` | 错误状态清除，只能清除可复位的错误 |
| 3126 | `FrictionCompensationOnOff(self, state)` | 关节摩擦力补偿开关 |
| 3148 | `SetFrictionValue_level(self, coeff)` | 设置关节摩擦力补偿系数-固定安装-正装 |
| 3170 | `SetFrictionValue_wall(self, coeff)` | 设置关节摩擦力补偿系数-固定安装-侧装 |
| 3192 | `SetFrictionValue_ceiling(self, coeff)` | 设置关节摩擦力补偿系数-固定安装-倒装 |
| 3214 | `SetFrictionValue_freedom(self, coeff)` | 设置关节摩擦力补偿系数-自由安装 |
| 3241 | `GetRobotInstallAngle(self)` | 获取机器人安装角度 |
| 3267 | `GetSysVarValue(self, id)` | 获取系统变量值 |
| 3294 | `GetActualJointPosDegree(self, flag=1)` | 获取当前关节位置 (角度) |
| 3313 | `GetActualJointPosRadian(self, flag=1)` | 获取关节当前位置 (弧度) |
| 3340 | `GetActualJointSpeedsDegree(self, flag=1)` | 获取关节反馈速度-deg/s |
| 3360 | `GetActualJointAccDegree(self, flag=1)` | 获取关节反馈加速度-deg/s^2 |
| 3380 | `GetTargetTCPCompositeSpeed(self, flag=1)` | 获取TCP指令合速度 |
| 3399 | `GetActualTCPCompositeSpeed(self, flag=1)` | 获取TCP反馈合速度 |
| 3418 | `GetTargetTCPSpeed(self, flag=1)` | 获取TCP指令速度 |
| 3438 | `GetActualTCPSpeed(self, flag=1)` | 获取TCP反馈速度 |
| 3458 | `GetActualTCPPose(self, flag=1)` | 获取当前工具位姿 |
| 3478 | `GetActualTCPNum(self, flag=1)` | 获取当前工具坐标系编号 |
| 3497 | `GetActualWObjNum(self, flag=1)` | 获取当前工件坐标系编号 |
| 3516 | `GetActualToolFlangePose(self, flag=1)` | 获取当前末端法兰位姿 |
| 3537 | `GetInverseKin(self, type, desc_pos, config=-1)` | 逆运动学，笛卡尔位姿求解关节位置 |
| 3568 | `GetInverseKinRef(self, type, desc_pos, joint_pos_ref)` | 逆运动学，工具位姿求解关节位置，参考指定关节位置求解 |
| 3599 | `GetInverseKinHasSolution(self, type, desc_pos, joint_pos_ref)` | 逆运动学，工具位姿求解关节位置是否有解 |
| 3628 | `GetForwardKin(self, joint_pos)` | 正运动学，关节位置求解工具位姿 |
| 3655 | `GetJointTorques(self, flag=1)` | 获取当前关节转矩 |
| 3675 | `GetTargetPayload(self, flag=1)` | 获取当前负载的质量 |
| 3702 | `GetTargetPayloadCog(self, flag=1)` | 获取当前负载的质心 |
| 3729 | `GetTCPOffset(self, flag=1)` | 获取当前工具坐标系 |
| 3756 | `GetWObjOffset(self, flag=1)` | 获取当前工件坐标系 |
| 3783 | `GetJointSoftLimitDeg(self, flag=1)` | 获取关节软限位角度 |
| 3811 | `GetSystemClock(self)` | 获取系统时间 |
| 3837 | `GetRobotCurJointsConfig(self)` | 获取机器人当前关节配置 |
| 3863 | `GetDefaultTransVel(self)` | 获取默认速度 |
| 3889 | `GetRobotMotionDone(self)` | 查询机器人运动是否完成 |
| 3906 | `GetRobotErrorCode(self)` | 查询机器人错误码 |
| 3924 | `GetRobotTeachingPoint(self, name)` | 查询机器人示教管理点位数据 |
| 3957 | `GetMotionQueueLength(self)` | 查询机器人运动队列缓存长度 |
| 3975 | `GetRobotEmergencyStopState(self)` | 获取机器人急停状态 |
| 3993 | `GetSafetyStopState(self)` | 获取安全停止信号 |
| 4012 | `GetSDKComState(self)` | 获取SDK与机器人的通讯状态 |
| 4044 | `GetSSHKeygen(self)` | 获取SSH公钥 |
| 4073 | `SetSSHScpCmd(self, mode, sshname, sship, usr_file_url, robot_file_url)` | 下发SCP指令 |
| 4100 | `ComputeFileMD5(self, file_path)` | 计算指定路径下文件的MD5值 |
| 4129 | `GetSoftwareVersion(self)` | 获取机器人版本信息 |
| 4162 | `GetSlaveHardVersion(self)` | 获取机器人硬件版本信息 |
| 4181 | `GetHardwareversion(self)` |  |
| 4214 | `GetSlaveFirmVersion(self)` | 获取机器人固件版本信息 |
| 4233 | `GetFirmwareVersion(self)` |  |
| 4259 | `GetDHCompensation(self)` | 获取DH补偿参数 |
| 4292 | `SetTPDParam(self, name, period_ms, type=1, di_choose=0, do_choose=0)` | 设置轨迹记录参数 |
| 4322 | `SetTPDStart(self, name, period_ms, type=1, di_choose=0, do_choose=0)` | 开始轨迹记录 |
| 4348 | `SetWebTPDStop(self)` | 停止轨迹记录 |
| 4369 | `SetTPDDelete(self, name)` | 删除轨迹记录 |
| 4391 | `LoadTPD(self, name)` | 轨迹预加载 |
| 4414 | `GetTPDStartPose(self, name)` | 获取轨迹起始位姿 |
| 4442 | `MoveTPD(self, name, blend, ovl)` | 轨迹复现 |
| 4470 | `LoadTrajectoryJ(self, name, ovl, opt=1)` | 轨迹预处理 |
| 4494 | `MoveTrajectoryJ(self)` | 轨迹复现 |
| 4518 | `GetTrajectoryStartPose(self, name)` | 获取轨迹起始位姿 |
| 4545 | `GetTrajectoryPointNum(self)` | 获取轨迹点编号 |
| 4570 | `SetTrajectoryJSpeed(self, ovl)` | 设置轨迹运行中的速度 |
| 4592 | `SetTrajectoryJForceTorque(self, ft)` | 设置轨迹运行中的力和扭矩 |
| 4614 | `SetTrajectoryJForceFx(self, fx)` | 设置轨迹运行中的沿x方向的力 |
| 4636 | `SetTrajectoryJForceFy(self, fy)` | 设置轨迹运行中的沿y方向的力 |
| 4658 | `SetTrajectoryJForceFz(self, fz)` | 设置轨迹运行中的沿z方向的力 |
| 4680 | `SetTrajectoryJTorqueTx(self, tx)` | 设置轨迹运行中的绕x轴的扭矩 |
| 4702 | `SetTrajectoryJTorqueTy(self, ty)` | 设置轨迹运行中的绕y轴的扭矩 |
| 4724 | `SetTrajectoryJTorqueTz(self, tz)` | 设置轨迹运行中的绕z轴的扭矩 |
| 4751 | `LoadDefaultProgConfig(self, flag, program_name)` | 设置开机自动加载默认的作业程序 |
| 4774 | `ProgramLoad(self, program_name)` | 加载指定的作业程序 |
| 4797 | `GetCurrentLine(self)` | 获取当前机器人作业程序的执行行号 |
| 4822 | `ProgramRun(self)` | 运行当前加载的作业程序 |
| 4845 | `ProgramPause(self)` | 暂停当前运行的作业程序 |
| 4866 | `ProgramResume(self)` | 恢复当前暂停的作业程序 |
| 4889 | `ProgramStop(self)` | 终止当前运行的作业程序 |
| 4911 | `GetProgramState(self)` | 获取机器人作业程序执行状态 |
| 4929 | `GetLoadedProgram(self)` | 获取已加载的作业程序名 |
| 4963 | `GetGripperConfig(self)` | 获取夹爪配置 |
| 4989 | `ActGripper(self, index, action)` | 激活夹爪 |
| 5021 | `MoveGripper(self, index, pos, vel, force, maxtime, block, type, rotNum, rotVel, rotTorque)` | 控制夹爪 |
| 5055 | `GetGripperMotionDone(self)` | 获取夹爪运动状态 |
| 5083 | `SetGripperConfig(self, company, device, softversion=0, bus=0)` | 配置夹爪 |
| 5111 | `ComputePrePick(self, desc_pos, zlength, zangle)` | 计算预抓取点-视觉 |
| 5142 | `ComputePostPick(self, desc_pos, zlength, zangle)` | 计算撤退点-视觉 |
| 5179 | `FT_GetConfig(self)` | 获取力传感器配置 |
| 5207 | `FT_SetConfig(self, company, device, softversion=0, bus=0)` | 力传感器配置 |
| 5232 | `FT_Activate(self, state)` | 力传感器激活 |
| 5254 | `FT_SetZero(self, state)` | 力传感器校零 |
| 5277 | `FT_SetRCS(self, ref, coord=[0, 0, 0, 0, 0, 0])` | 设置力传感器参考坐标系 |
| 5301 | `FT_PdIdenCompute(self)` | 负载重量辨识计算 |
| 5326 | `FT_PdIdenRecord(self, tool_id)` | 负载重量辨识记录 |
| 5349 | `FT_PdCogIdenCompute(self)` | 负载质心辨识计算 |
| 5375 | `FT_PdCogIdenRecord(self, tool_id, index)` | 负载质心辨识记录 |
| 5399 | `FT_GetForceTorqueRCS(self)` | 获取参考坐标系下力/扭矩数据 |
| 5418 | `FT_GetForceTorqueOrigin(self)` | 获取力传感器原始力/扭矩数据 |
| 5443 | `FT_Guard(self, flag, sensor_num, select, force_torque, max_threshold, min_threshold)` | 碰撞守护 |
| 5484 | `FT_Control(self, flag, sensor_id, select, ft, ft_pid, adj_sign, ILC_sign, max_dis, max_ang, M=None, B=None, polishRadio=0, filter_Sign=0, posAdapt_sign=0, isNoBlock=0)` | 恒力控制 |
| 5531 | `FT_SpiralSearch(self, rcs, ft, dr=0.7, max_t_ms=60000, max_vel=5)` | 螺旋线探索 |
| 5563 | `FT_RotInsertion(self, rcs, ft, orn, angVelRot=3, angleMax=45, angAccmax=0, rotorn=1)` | 旋转插入 |
| 5596 | `FT_LinInsertion(self, rcs, ft, disMax, linorn, lin_v=1.0, lin_a=1.0)` | 直线插入 |
| 5623 | `FT_CalCenterStart(self)` | 计算中间平面位置开始 |
| 5645 | `FT_CalCenterEnd(self)` | 计算中间平面位置结束 |
| 5676 | `FT_FindSurface(self, rcs, dir, axis, disMax, ft, lin_v=3.0, lin_a=0.0)` | 表面定位 |
| 5703 | `FT_ComplianceStop(self)` | 柔顺控制关闭 |
| 5725 | `FT_ComplianceStart(self, p, force)` | 柔顺控制开启 |
| 5748 | `LoadIdentifyDynFilterInit(self)` | 负载辨识滤波初始化 |
| 5769 | `LoadIdentifyDynVarInit(self)` | 负载辨识变量初始化 |
| 5792 | `LoadIdentifyMain(self, joint_torque, joint_pos, t)` | 负载辨识主程序 |
| 5818 | `LoadIdentifyGetResult(self, gain)` | 获取负载辨识结果 |
| 5848 | `ConveyorStartEnd(self, status)` | 传动带启动、停止 |
| 5872 | `ConveyorPointIORecord(self)` | 记录IO检测点 |
| 5893 | `ConveyorPointARecord(self)` | 记录A点 |
| 5914 | `ConveyorRefPointRecord(self)` | 记录参考点 |
| 5935 | `ConveyorPointBRecord(self)` | 记录B点 |
| 5956 | `ConveyorIODetect(self, max_t)` | 传送带工件IO检测 |
| 5978 | `ConveyorGetTrackData(self, mode)` | 获取物体当前位置 |
| 6000 | `ConveyorTrackStart(self, status)` | 传动带跟踪开始 |
| 6022 | `ConveyorTrackEnd(self)` | 传动带跟踪停止 |
| 6048 | `ConveyorSetParam(self, param, followType, startDis=0, endDis=100)` | 传动带参数配置 |
| 6073 | `ConveyorCatchPointComp(self, cmp)` | 传动带抓取点补偿 |
| 6101 | `ConveyorTrackMoveL(self, name, tool, wobj, vel=20, acc=100, ovl=100, blendR=-1.0)` | 直线运动 |
| 6138 | `ARCStart(self, ioType, arcNum, timeout)` | 焊接开始 |
| 6164 | `ARCEnd(self, ioType, arcNum, timeout)` | 焊接结束 |
| 6192 | `WeldingSetCurrentRelation(self, currentMin, currentMax, outputVoltageMin, outputVoltageMax, AOIndex)` | 设置焊接电流与输出模拟量对应关系 |
| 6222 | `WeldingSetVoltageRelation(self, weldVoltageMin, weldVoltageMax, outputVoltageMin, outputVoltageMax, AOIndex)` | 设置焊接电压与输出模拟量对应关系 |
| 6253 | `WeldingGetCurrentRelation(self)` | 获取焊接电流与输出模拟量对应关系 |
| 6285 | `WeldingGetVoltageRelation(self)` | 获取焊接电压与输出模拟量对应关系 |
| 6316 | `WeldingSetCurrent(self, ioType, current, AOIndex, blend)` | 设置焊接电流 |
| 6344 | `WeldingSetVoltage(self, ioType, voltage, AOIndex, blend)` | 设置焊接电压 |
| 6382 | `WeaveSetPara(self, weaveNum, weaveType, weaveFrequency, weaveIncStayTime, weaveRange, weaveLeftRange, weaveRightRange, additionalStayTime, weaveLeftStayTime, weaveRightStayTime, weaveCircleRadio, weaveStationary, weaveYawAngle=0, weaveRotAngle=0)` | 设置摆动参数 |
| 6429 | `WeaveOnlineSetPara(self, weaveNum, weaveType, weaveFrequency, weaveIncStayTime, weaveRange, weaveLeftStayTime, weaveRightStayTime, weaveCircleRadio, weaveStationary)` | 即时设置摆动参数 |
| 6465 | `WeaveStart(self, weaveNum)` | 摆动开始 |
| 6490 | `WeaveEnd(self, weaveNum)` | 摆动结束 |
| 6516 | `SetForwardWireFeed(self, ioType, wireFeed)` | 正向送丝 |
| 6543 | `SetReverseWireFeed(self, ioType, wireFeed)` | 反向送丝 |
| 6570 | `SetAspirated(self, ioType, airControl)` | 送气 |
| 6603 | `GetSegmentWeldPoint(self, startPos, endPos, startDistance)` | 段焊获取位置和姿态 |
| 6661 | `SegmentWeldStart(self, startDesePos, endDesePos, startJPos, endJPos, weldLength, noWeldLength, weldIOType, arcNum, weldTimeout, isWeave, weaveNum, tool, user, vel=20.0, acc=0.0, ovl=100.0, blendR=-1.0, exaxis_pos=[0.0, 0.0, 0.0, 0.0], search=0, offset_flag=0, offset_pos=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0])` | 分段焊接启动 |
| 6872 | `SegmentWeldEnd(self, ioType, arcNum, timeout)` | 分段焊接终止 |
| 6900 | `LoggerInit(self, output_model=1, file_path='', file_num=5)` | 初始化日志参数 |
| 6911 | `SetLoggerLevel(self, lvl=1)` | 设置日志过滤等级 |
| 6925 | `PointTableDownLoad(self, point_table_name, save_file_path)` | 下载点位表数据库 |
| 6988 | `PointTableUpLoad(self, point_table_file_path)` | 上传点位表数据库 |
| 7055 | `PointTableSwitch(self, point_table_name)` | 点位表切换 |
| 7075 | `PointTableUpdateLua(self, point_table_name, lua_file_name)` | 点位表更新lua文件 |
| 7107 | `__FileDownLoad(self, fileType, fileName, saveFilePath)` | 下载文件 |
| 7173 | `__FileUpLoad(self, fileType, filePath)` | 上传文件 |
| 7236 | `__FileDelete(self, fileType, fileName)` | 删除文件 |
| 7249 | `LuaDownLoad(self, fileName, savePath)` | 下载Lua文件 |
| 7259 | `LuaUpload(self, filePath)` | 上传Lua文件 |
| 7280 | `LuaDelete(self, fileName)` | 删除Lua文件 |
| 7293 | `GetLuaList(self)` | 获取当前所有lua文件名称 |
| 7317 | `AuxServoSetParam(self, servoId, servoCompany, servoModel, servoSoftVersion, servoResolution, axisMechTransRatio)` | 设置485扩展轴参数 |
| 7351 | `AuxServoGetParam(self, servoId)` | 获取485扩展轴配置参数 |
| 7378 | `AuxServoEnable(self, servoId, status)` | 设置485扩展轴使能/去使能 |
| 7402 | `AuxServoSetControlMode(self, servoId, mode)` | 设置485扩展轴控制模式 |
| 7428 | `AuxServoSetTargetPos(self, servoId, pos, speed, acc=100)` | 设置485扩展轴目标位置(位置模式) |
| 7455 | `AuxServoSetTargetSpeed(self, servoId, speed, acc)` | 设置485扩展轴目标速度(速度模式) |
| 7480 | `AuxServoSetTargetTorque(self, servoId, torque)` | 设置485扩展轴目标转矩(力矩模式) |
| 7507 | `AuxServoHoming(self, servoId, mode, searchVel, latchVel, acc=100)` | 设置485扩展轴回零 |
| 7533 | `AuxServoClearError(self, servoId)` | 清除485扩展轴错误信息 |
| 7560 | `AuxServoGetStatus(self, servoId)` | 获取485扩展轴伺服状态 |
| 7586 | `AuxServosetStatusID(self, servoId)` | 设置状态反馈中485扩展轴数据轴号 |
| 7608 | `SetExDevProtocol(self, protocol)` | 设置机器人外设协议 |
| 7630 | `GetExDevProtocol(self)` | 获取机器人外设协议 |
| 7655 | `SetOaccScale(self, acc)` | 设置机器人加速度 |
| 7680 | `MoveAOStart(self, AONum, maxTCPSpeed=1000, maxAOPercent=100, zeroZoneCmp=20)` | 控制箱AO飞拍开始 |
| 7704 | `MoveAOStop(self)` | 控制箱AO飞拍停止 |
| 7728 | `MoveToolAOStart(self, AONum, maxTCPSpeed=1000, maxAOPercent=100, zeroZoneCmp=20)` | 末端AO飞拍开始 |
| 7752 | `MoveToolAOStop(self)` | 末端AO飞拍停止 |
| 7782 | `ExtDevSetUDPComParam(self, ip, port, period, lossPkgTime, lossPkgNum, disconnectTime, reconnectEnable, reconnectPeriod, reconnectNum, selfConnect)` | UDP扩展轴通讯参数配置 |
| 7825 | `ExtDevGetUDPComParam(self)` | 获取UDP扩展轴通讯参数 |
| 7849 | `ExtDevLoadUDPDriver(self)` | 加载UDP通信 |
| 7869 | `ExtDevUnloadUDPDriver(self)` | 卸载UDP通信 |
| 7889 | `ExtDevUDPClientComReset(self)` | UDP扩展轴通信异常断开后恢复连接 |
| 7909 | `ExtDevUDPClientComClose(self)` | UDP扩展轴通信异常断开后关闭通讯 |
| 7930 | `SetRobotPosToAxis(self, installType)` | 设置扩展机器人相对扩展轴位置 |
| 7960 | `SetAxisDHParaConfig(self, axisConfig, axisDHd1, axisDHd2, axisDHd3, axisDHd4, axisDHa1, axisDHa2, axisDHa3, axisDHa4)` | 设置扩展轴系统DH参数配置 |
| 8004 | `ExtAxisParamConfig(self, axisId, axisType, axisDirection, axisMax, axisMin, axisVel, axisAcc, axisLead, encResolution, axisOffect, axisCompany, axisModel, axisEncType)` | UDP扩展轴参数配置 |
| 8043 | `GetExAxisDriverConfig(self, axisId)` | 获取扩展轴驱动器配置信息 |
| 8068 | `ExtAxisSetRefPoint(self, pointNum)` | 设置扩展轴坐标系参考点-四点法 |
| 8090 | `ExtAxisComputeECoordSys(self)` | 计算扩展轴坐标系-四点法 |
| 8111 | `SetRefPointInExAxisEnd(self, pos)` | 设置标定参考点在变位机末端坐标系下位姿 |
| 8133 | `PositionorSetRefPoint(self, pointNum)` | 变位机坐标系参考点设置 |
| 8155 | `PositionorComputeECoordSys(self)` | 变位机坐标系计算-四点法 |
| 8183 | `ExtAxisActiveECoordSys(self, axisCoordNum, toolNum, coord, calibFlag)` | 应用扩展轴坐标系 |
| 8210 | `ExtAxisServoOn(self, axisID, status)` | UDP扩展轴使能 |
| 8236 | `ExtAxisSetHoming(self, axisID, mode, searchVel, latchVel)` | UDP扩展轴回零 |
| 8265 | `ExtAxisStartJog(self, axisID, direction, vel, acc, maxDistance)` | UDP扩展轴点动开始 |
| 8293 | `ExtAxisStopJog(self, axisID)` | UDP扩展轴点动停止 |
| 8310 | `SetAuxDO(self, DONum, bOpen, smooth, block)` | 设置扩展DO |
| 8343 | `SetAuxAO(self, AONum, value, block)` | 设置扩展AO |
| 8369 | `SetAuxDIFilterTime(self, filterTime)` | 设置扩展DI输入滤波时间 |
| 8392 | `SetAuxAIFilterTime(self, AINum, filterTime)` | 设置扩展AI输入滤波时间 |
| 8418 | `WaitAuxDI(self, DINum, bOpen, time, errorAlarm)` | 等待扩展DI输入 |
| 8449 | `WaitAuxAI(self, AINum, sign, value, time, errorAlarm)` | 等待扩展AI输入 |
| 8478 | `GetAuxDI(self, DINum, isNoBlock)` | 获取扩展DI值 |
| 8507 | `GetAuxAI(self, AINum, isNoBlock)` | 获取扩展AI值 |
| 8536 | `ExtAxisMove(self, pos, ovl, blend=-1)` | UDP扩展轴运动 |
| 8572 | `ExtAxisSyncMoveJ(self, joint_pos, tool, user, exaxis_pos, desc_pos=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0], vel=20.0, acc=0.0, ovl=100.0, blendT=-1.0, offset_flag=0, offset_pos=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0])` | UDP扩展轴与机器人关节运动同步运动(自动正/逆运动学计算) |
| 8631 | `ExtAxisSyncMoveL(self, desc_pos, tool, user, exaxis_pos, joint_pos=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0], vel=20.0, acc=0.0, ovl=100.0, blendR=-1.0, search=0, offset_flag=0, offset_pos=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0], config=-1)` | UDP扩展轴与机器人直线运动同步运动(自动正/逆运动学计算) |
| 8701 | `ExtAxisSyncMoveC(self, desc_pos_p, tool_p, user_p, exaxis_pos_p, desc_pos_t, tool_t, user_t, exaxis_pos_t, joint_pos_p=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0], joint_pos_t=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0], vel_p=20.0, acc_p=100.0, offset_flag_p=0, offset_pos_p=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0], vel_t=20.0, acc_t=100.0, offset_flag_t=0, offset_pos_t=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0], ovl=100.0, blendR=-1.0, config=-1)` | UDP扩展轴与机器人圆弧运动同步运动(自动正/逆运动学计算) |
| 8783 | `WireSearchStart(self, refPos, searchVel, searchDis, autoBackFlag, autoBackVel, autoBackDis, offectFlag)` | 焊丝寻位开始 |
| 8816 | `WireSearchEnd(self, refPos, searchVel, searchDis, autoBackFlag, autoBackVel, autoBackDis, offectFlag)` | 焊丝寻位结束 |
| 8848 | `GetWireSearchOffset(self, seamType, method, varNameRef, varNameRes)` | 计算焊丝寻位偏移量 |
| 8882 | `WireSearchWait(self, varname)` | 等待焊丝寻位完成 |
| 8904 | `SetPointToDatabase(self, varName, pos)` | 焊丝寻位接触点写入数据库 |
| 8945 | `ArcWeldTraceControl(self, flag, delaytime, isLeftRight, klr, tStartLr, stepMaxLr, sumMaxLr, isUpLow, kud, tStartUd, stepMaxUd, sumMaxUd, axisSelect, referenceType, referSampleStartUd, referSampleCountUd, referenceCurrent, offsetType, offsetParameter)` | 电弧跟踪控制 |
| 8987 | `ArcWeldTraceExtAIChannelConfig(self, channel)` | 电弧跟踪AI通带选择 |
| 9018 | `EndForceDragControl(self, status, asaptiveFlag, interfereDragFlag, ingularityConstraintsFlag, forceCollisionFlag, M, B, K, F, Fmax, Vmax)` | 力传感器辅助拖动 |
| 9050 | `SetForceSensorDragAutoFlag(self, status)` | 报错清除后力传感器自动开启 |
| 9078 | `ForceAndJointImpedanceStartStop(self, status, impedanceFlag, lamdeDain, KGain, BGain, dragMaxTcpVel, dragMaxTcpOriVel)` | 设置六维力和关节阻抗混合拖动开关及参数 |
| 9110 | `GetForceAndTorqueDragState(self)` | 获取力传感器拖动开关状态 |
| 9135 | `SetForceSensorPayload(self, weight)` | 设置力传感器下负载重量 |
| 9159 | `SetForceSensorPayloadCog(self, x, y, z)` | 设置力传感器下负载重量 |
| 9183 | `GetForceSensorPayload(self)` | 获取力传感器下负载重量 |
| 9211 | `GetForceSensorPayloadCog(self)` | 获取力传感器下负载质心 |
| 9236 | `ForceSensorAutoComputeLoad(self)` | 力传感器自动校零 |
| 9291 | `ForceSensorSetSaveDataFlag(self, recordCount)` | 传感器自动校零数据记录 |
| 9313 | `ForceSensorComputeLoad(self)` | 传感器自动校零计算 |
| 9341 | `AxleSensorConfig(self, idCompany, idDevice, idSoftware, idBus)` | 末端传感器配置 |
| 9368 | `AxleSensorConfigGet(self)` | 获取末端传感器配置 |
| 9393 | `AxleSensorActivate(self, actFlag)` | 末端传感器激活 |
| 9421 | `AxleSensorRegWrite(self, devAddr, regHAddr, regLAddr, regNum, data1, data2, isNoBlock)` | 末端传感器寄存器写入 |
| 9449 | `SetOutputResetCtlBoxDO(self, resetFlag)` | 设置控制箱DO停止/暂停后输出是否复位 |
| 9471 | `SetOutputResetCtlBoxAO(self, resetFlag)` | 设置控制箱AO停止/暂停后输出是否复位 |
| 9493 | `SetOutputResetAxleDO(self, resetFlag)` | 设置末端工具DO停止/暂停后输出是否复位 |
| 9515 | `SetOutputResetAxleAO(self, resetFlag)` | 设置末端工具AO停止/暂停后输出是否复位 |
| 9537 | `SetOutputResetExtDO(self, resetFlag)` | 设置扩展DO停止/暂停后输出是否复位 |
| 9559 | `SetOutputResetExtAO(self, resetFlag)` | 设置扩展AO停止/暂停后输出是否复位 |
| 9581 | `SetOutputResetSmartToolDO(self, resetFlag)` | 设置SmartTool停止/暂停后输出是否复位 |
| 9604 | `WeaveStartSim(self, weaveNum)` | 仿真摆动开始 |
| 9626 | `WeaveEndSim(self, weaveNum)` | 仿真摆动结束 |
| 9648 | `WeaveInspectStart(self, weaveNum)` | 开始轨迹检测预警(不运动) |
| 9670 | `WeaveInspectEnd(self, weaveNum)` | 结束轨迹检测预警(不运动) |
| 9702 | `WeldingSetProcessParam(self, id, startCurrent, startVoltage, startTime, weldCurrent, weldVoltage, endCurrent, endVoltage, endTime)` | 设置焊接工艺曲线参数 |
| 9742 | `WeldingGetProcessParam(self, id)` | 获取焊接工艺曲线参数 |
| 9768 | `SetAirControlExtDoNum(self, DONum)` | 扩展IO-配置焊机气体检测信号 |
| 9790 | `SetArcStartExtDoNum(self, DONum)` | 扩展IO-配置焊机起弧信号 |
| 9812 | `SetWireReverseFeedExtDoNum(self, DONum)` | 扩展IO-配置焊机反向送丝信号 |
| 9834 | `SetWireForwardFeedExtDoNum(self, DONum)` | 扩展IO-配置焊机正向送丝信号 |
| 9856 | `SetArcDoneExtDiNum(self, DINum)` | 扩展IO-配置焊机起弧成功信号 |
| 9878 | `SetWeldReadyExtDiNum(self, DINum)` | 扩展IO-配置焊机准备信号 |
| 9901 | `SetExtDIWeldBreakOffRecover(self, reWeldDINum, abortWeldDINum)` | 扩展IO-配置焊接中断恢复信号 |
| 9927 | `SetCollisionDetectionMethod(self, method, thresholdMode)` | 设置机器人碰撞检测方法 |
| 9950 | `SetStaticCollisionOnOff(self, status)` | 设置静态下碰撞检测开始关闭 |
| 9973 | `SetPowerLimit(self, status, power)` | 关节扭矩功率检测 |
| 9996 | `SetRobotRealtimeStateSamplePeriod(self, period)` | 设置机器人 20004 端口反馈周期 |
| 10019 | `GetRobotRealtimeStateSamplePeriod(self)` | 获取机器人 20004 端口反馈周期 |
| 10045 | `GetJointDriverTorque(self)` | 获取关节驱动器当前扭矩 |
| 10058 | `GetJointDriverTemperature(self)` | 获取关节驱动器当前温度 |
| 10072 | `ArcWeldTraceReplayStart(self)` | 电弧追踪 + 多层多道补偿开启 |
| 10094 | `ArcWeldTraceReplayEnd(self)` | 电弧追踪 + 多层多道补偿关闭 |
| 10121 | `MultilayerOffsetTrsfToBase(self, pointo, pointX, pointZ, dx, dz, dry)` | 偏移量坐标变化-多层多道焊 |
| 10153 | `AngularSpeedStart(self, ratio)` | 指定姿态速度开启 |
| 10174 | `AngularSpeedEnd(self)` | 指定姿态速度关闭 |
| 10196 | `SoftwareUpgrade(self, filePath, block)` | 机器人软件升级 |
| 10233 | `GetSoftwareUpgradeState(self)` | 获取机器人软件升级状态 |
| 10245 | `AuxServoSetAcc(self, acc, dec)` | 设置485扩展轴运动加减速度 |
| 10268 | `AuxServoSetEmergencyStopAcc(self, acc, dec)` | 设置485扩展轴急停加减速度 |
| 10292 | `AuxServoGetEmergencyStopAcc(self)` | 获取485扩展轴急停加减速度 |
| 10317 | `AuxServoGetAcc(self)` | 获取485扩展轴运动加减速度 |
| 10347 | `GetAxleCommunicationParam(self)` | 获取末端通讯参数 |
| 10376 | `SetAxleCommunicationParam(self, baudRate, dataBit, stopBit, verify, timeout, timeoutTimes, period)` | 设置末端通讯参数 |
| 10403 | `SetAxleFileType(self, type)` | 设置末端文件传输类型 |
| 10424 | `SetAxleLuaEnable(self, enable)` | 设置启用末端LUA执行 |
| 10445 | `SetRecoverAxleLuaErr(self, enable)` | 末端LUA文件异常错误恢复 |
| 10465 | `GetAxleLuaEnableStatus(self)` | 获取末端LUA执行使能状态 |
| 10490 | `SetAxleLuaEnableDeviceType(self, forceSensorEnable, gripperEnable, IOEnable)` | 设置末端LUA末端设备启用类型 |
| 10515 | `GetAxleLuaEnableDeviceType(self)` | 获取末端LUA末端设备启用类型 |
| 10540 | `GetAxleLuaEnableDevice(self)` | 获取当前配置的末端设备 |
| 10572 | `SetAxleLuaGripperFunc(self, id, func)` | 设置启用夹爪动作控制功能 |
| 10596 | `GetAxleLuaGripperFunc(self, id)` | 获取启用夹爪动作控制功能 |
| 10628 | `SetCtrlOpenLUAName(self, id, name)` | 设置控制器外设协议LUA文件名 |
| 10650 | `GetCtrlOpenLUAName(self)` | 获取当前配置的控制器外设协议LUA文件名 |
| 10679 | `LoadCtrlOpenLUA(self, id)` | 加载控制器LUA协议 |
| 10701 | `UnloadCtrlOpenLUA(self, id)` | 卸载控制器LUA协议 |
| 10723 | `SetCtrlOpenLuaErrCode(self, id)` | 设置控制器LUA协议错误码 |
| 10747 | `SlaveFileWrite(self, type, slaveID, fileName)` | 机器人Ethercat从站文件写入 |
| 10770 | `SetSysServoBootMode(self)` | 机器人Ethercat从站进入boot模式 |
| 10791 | `AxleLuaUpload(self, filePath)` | 上传末端Lua开放协议文件 |
| 10823 | `TractorEnable(self, enable)` | 可移动装置使能 |
| 10844 | `TractorHoming(self)` | 可移动装置回零 |
| 10866 | `TractorMoveL(self, distance, vel)` | 可移动装置直线运动 |
| 10893 | `TractorMoveC(self, radio, angle, vel)` | 可移动装置圆弧运动 |
| 10919 | `TractorStop(self)` | 可移动装置停止运动 |
| 10942 | `SetWireSearchExtDIONum(self, searchDoneDINum, searchStartDONum)` | 设置焊丝寻位扩展IO端口 |
| 10966 | `SetWeldMachineCtrlModeExtDoNum(self, DONum)` | 设置焊机控制模式扩展DO端口 |
| 10989 | `SetWeldMachineCtrlMode(self, mode)` | 设置焊机控制模式 |
| 11011 | `CloseRPC(self)` | 关闭RPC |
| 11064 | `SingularAvoidStart(self, protectMode, minShoulderPos=100, minElbowPos=50, minWristPos=10)` | 开始奇异位姿保护 |
| 11089 | `SingularAvoidEnd(self)` | 停止奇异位姿保护 |
| 11112 | `GetGripperRotNum(self)` | 获取旋转夹爪的旋转圈数 |
| 11125 | `GetGripperRotSpeed(self)` | 获取旋转夹爪的旋转速度百分比 |
| 11138 | `GetGripperRotTorque(self)` | 获取旋转夹爪的旋转力矩百分比 |
| 11151 | `PtpFIRPlanningStart(self, maxAcc, maxJek)` | 开始Ptp运动FIR滤波 |
| 11174 | `PtpFIRPlanningEnd(self)` | 关闭Ptp运动FIR滤波 |
| 11196 | `TrajectoryJUpLoad(self, filePath)` | 上传轨迹J文件 |
| 11210 | `TrajectoryJDelete(self, fileName)` | 删除轨迹J文件 |
| 11227 | `LinArcFIRPlanningStart(self, maxAccLin, maxAccDeg, maxJerkLin, maxJerkDeg)` | 开始LIN、ARC运动FIR滤波 |
| 11252 | `LinArcFIRPlanningEnd(self)` | 关闭LIN、ARC运动FIR滤波 |
| 11275 | `ToolTrsfStart(self, toolNum)` | 工具坐标系转换开始 |
| 11297 | `ToolTrsfEnd(self)` | 工具坐标系转换结束 |
| 11323 | `ComputeToolCoordWithPoints(self, method, pos)` | 根据点位信息计算工具坐标系 |
| 11364 | `ComputeWObjCoordWithPoints(self, method, pos, refFrame)` | 根据点位信息计算工件坐标系 |
| 11396 | `WeldingSetCheckArcInterruptionParam(self, checkEnable, arcInterruptTimeLength)` | 设置机器人焊接电弧意外中断检测参数 |
| 11421 | `WeldingGetCheckArcInterruptionParam(self)` | 获取机器人焊接电弧意外中断检测参数 |
| 11449 | `WeldingSetReWeldAfterBreakOffParam(self, enable, length, velocity, moveType)` | 设置机器人焊接中断恢复参数 |
| 11478 | `WeldingGetReWeldAfterBreakOffParam(self)` | 获取机器人焊接中断恢复参数 |
| 11502 | `WeldingStartReWeldAfterBreakOff(self)` | 设置机器人焊接中断后恢复焊接 |
| 11523 | `WeldingAbortWeldAfterBreakOff(self)` | 设置机器人焊接中断后退出焊接 |
| 11552 | `LaserSensorRecord(self, status, delayMode, delayTime, delayDisExAxisNum, delayDis, sensitivePara, speed)` |  |
| 11581 | `LaserTrackingLaserOn(self, weldId)` |  |
| 11603 | `LaserTrackingLaserOff(self)` |  |
| 11625 | `LaserTrackingTrackOn(self, coordId)` |  |
| 11647 | `LaserTrackingTrackOff(self)` |  |
| 11674 | `LaserTrackingSearchStart(self, direction, directionPoint, vel, distance, timeout, posSensorNum)` |  |
| 11701 | `LaserTrackingSearchStop(self)` | 激光寻位结束 |
| 11728 | `WeaveChangeStart(self, weaveChangeFlag, weaveNum, velStart, velEnd)` | 摆动渐变开始 |
| 11753 | `WeaveChangeEnd(self)` | 摆动渐变结束 |
| 11785 | `LoadTrajectoryLA(self, name, mode, errorLim, type, precision, vamx, amax, jmax, flag)` | 轨迹预处理(轨迹前瞻) |
| 11818 | `MoveTrajectoryLA(self)` | 轨迹复现(轨迹前瞻) |
| 11845 | `CustomCollisionDetectionStart(self, flag, jointDetectionThreshould, tcpDetectionThreshould, block)` | 自定义碰撞检测阈值功能开始，设置关节端和TCP端的碰撞检测阈值 |
| 11872 | `CustomCollisionDetectionEnd(self)` | 自定义碰撞检测阈值功能关闭 |
| 11897 | `GetRobotRealTimeState(self)` | 获取机器人状态 |
| 11908 | `StopMove(self)` | 停止运动 |
| 11921 | `AccSmoothStart(self, saveFlag)` | 加速度平滑开启 |
| 11947 | `AccSmoothEnd(self, saveFlag)` | 加速度平滑关闭 |
| 11975 | `RbLogDownload(self, savePath)` | 控制器日志下载 |
| 11999 | `AllDataSourceDownload(self, savePath)` | 所有数据源下载 |
| 12023 | `DataPackageDownload(self, savePath)` | 数据备份包下载 |
| 12047 | `GetRobotSN(self)` | 获取控制箱SN码 |
| 12072 | `ShutDownRobotOS(self)` | 关闭机器人操作系统 |
| 12095 | `ConveyorComDetect(self, timeout)` | 传送带通讯输入检测 |
| 12119 | `ConveyorComDetectTrigger(self)` | 传送带通讯输入检测触发 |
| 12148 | `ArcWeldTraceAIChannelCurrent(self, channel)` | 电弧跟踪焊机电流反馈AI通道选择 |
| 12171 | `ArcWeldTraceAIChannelVoltage(self, channel)` | 电弧跟踪焊机电压反馈AI通道选择 |
| 12197 | `ArcWeldTraceCurrentPara(self, AILow=0, AIHigh=10, currentLow=0, currentHigh=100)` | 电弧跟踪焊机电流反馈转换参数 |
| 12226 | `ArcWeldTraceVoltagePara(self, AILow=0, AIHigh=10, voltageLow=0, voltageHigh=100)` | 电弧跟踪焊机电压反馈转换参数 |
| 12257 | `WeldingSetVoltageGradualChangeStart(self, IOType, voltageStart, voltageEnd, AOIndex, blend)` | 设置焊接电压渐变开始 |
| 12283 | `WeldingSetVoltageGradualChangeEnd(self)` | 设置焊接电压渐变结束 |
| 12309 | `WeldingSetCurrentGradualChangeStart(self, IOType, currentStart, currentEnd, AOIndex, blend)` | 设置焊接电流渐变开始 |
| 12335 | `WeldingSetCurrentGradualChangeEnd(self)` | 设置焊接电流渐变结束 |
| 12358 | `GetSmarttoolBtnState(self)` | 获取SmartTool按钮状态 |
| 12370 | `ExtAxisGetCoord(self)` | 获取扩展轴坐标系 |
| 12399 | `GetGripperActivateStatus(self)` | 获取夹爪激活状态 |
| 12412 | `GetGripperCurPosition(self)` | 获取夹爪位置 |
| 12425 | `GetGripperCurCurrent(self)` | 获取夹爪电流 |
| 12438 | `GetGripperVoltage(self)` | 获取夹爪电压 |
| 12451 | `GetGripperTemp(self)` | 获取夹爪温度 |
| 12464 | `GetGripperCurSpeed(self)` | 获取夹爪速度 |
| 12478 | `SetWideBoxTempFanMonitorParam(self, enable, period)` | 设置宽电压控制箱温度及风扇转速监控参数 |
| 12503 | `GetWideBoxTempFanMonitorParam(self)` | 获取宽电压控制箱温度及风扇转速监控参数 |
| 12531 | `SetFocusCalibPoint(self, pointNum, point)` | 设置焦点标定点 |
| 12555 | `ComputeFocusCalib(self, pointNum)` | 计算焦点标定结果 |
| 12584 | `FocusStart(self, kp=50.0, kpredic=19.0, aMax=1440, vMax=180, type=0)` | 开启焦点跟随 |
| 12608 | `FocusEnd(self)` | 停止焦点跟随 |
| 12628 | `SetFocusPosition(self, pos)` | 设置焦点坐标 |
| 12650 | `SetEncoderUpgrade(self, path)` | 设置编码器升级 |
| 12672 | `SetJointFirmwareUpgrade(self, type, path)` | 设置关节固件升级 |
| 12693 | `SetCtrlFirmwareUpgrade(self, type, path)` | 设置控制箱固件升级 |
| 12712 | `SetEndFirmwareUpgrade(self, type, path)` | 设置末端固件升级 |
| 12730 | `JointAllParamUpgrade(self, path)` | 关节全参数配置文件升级 |
| 12751 | `LaserRecordPoint(self, coordID)` | 激光传感器记录点 |
| 12782 | `SetExAxisRobotPlan(self, strategy)` | 设置扩展轴与机器人同步运动策略 |
| 12806 | `GetFieldBusConfig(self)` | 获取从站板卡参数 |
| 12832 | `FieldBusSlaveWriteDO(self, DOIndex, wirteNum, status)` | 写入从站DO |
| 12857 | `FieldBusSlaveWriteAO(self, AOIndex, wirteNum, status)` | 写入从站AO |
| 12882 | `FieldBusSlaveReadDI(self, DOIndex, readeNum)` | 读取从站DI |
| 12910 | `FieldBusSlaveReadAI(self, AOIndex, readeNum)` | 读取从站AI |
| 12938 | `FieldBusSlaveWaitDI(self, DIIndex, status, waitMs)` | 等待扩展DI输入 |
| 12964 | `FieldBusSlaveWaitAI(self, AIIndex, waitType, value, waitMs)` | 等待扩展AI输入 |
| 12990 | `SetSuckerCtrl(self, slaveID, len, ctrlValue)` | 控制阵列式吸盘 |
| 13016 | `GetSuckerState(self, slaveID)` | 获取阵列式吸盘状态 |
| 13043 | `WaitSuckerState(self, slaveID, state, ms)` | 等待吸盘状态 |
| 13067 | `OpenLuaUpload(self, filePath)` | 上传开放协议的Lua文件 |
| 13089 | `SetTorqueDetectionSwitch(self, flag)` | 设置拖动开启前负载力检测 |
| 13134 | `LaserTrackingLaserOnOff(self, OnOff, weldId=0)` | 激光外设打开关闭函数 |
| 13157 | `LaserTrackingTrackOnOff(self, OnOff, coordId)` | 激光跟踪开始结束函数 |
| 13183 | `LaserTrackingSearchStart_xyz(self, direction, vel, distance, timeout, posSensorNum)` | 激光寻位-固定方向 |
| 13212 | `LaserTrackingSearchStart_point(self, directionPoint, vel, distance, timeout, posSensorNum)` | 激光寻位-任意方向 |
| 13238 | `LaserTrackingSensorConfig(self, ip, port)` | 激光IP配置 |
| 13260 | `LaserTrackingSensorSamplePeriod(self, period)` | 激光外设采样周期配置 |
| 13281 | `LoadPosSensorDriver(self, type)` | 激光外设驱动加载 |
| 13301 | `UnLoadPosSensorDriver(self)` | 激光外设驱动卸载 |
| 13322 | `LaserSensorRecord1(self, status, delayTime)` | 激光焊缝轨迹记录 |
| 13345 | `LaserSensorReplay(self, delayTime, speed)` | 激光焊缝轨迹复现 |
| 13366 | `MoveLTR(self)` | 激光跟踪复现 |
| 13391 | `LaserSensorRecordandReplay(self, delayMode, delayTime, delayDisExAxisNum, delayDis, sensitivePara, speed)` | 激光焊缝轨迹复现 |
| 13418 | `MoveToLaserRecordStart(self, moveType, ovl)` | 运动到焊缝记录的起点 |
| 13441 | `MoveToLaserRecordEnd(self, moveType, ovl)` | 运动到焊缝记录的终点 |
| 13468 | `MoveToLaserSeamPos(self, moveFlag, ovl, dataFlag, plateType, trackOffectType, offset)` | 运动到激光传感器寻位点 |
| 13499 | `GetLaserSeamPos(self, trackOffectType, offset)` | 获取激光传感器寻位点坐标信息 |
| 13543 | `ImpedanceControlStartStop(self, status, workSpace, forceThreshold, m, b, k, maxV, maxVA, maxW, maxWA)` | 阻抗启停控制 |
| 13580 | `GetToolCoordWithID(self, id)` | 根据编号获取工具坐标系 |
| 13605 | `GetWObjCoordWithID(self, id)` | 根据编号获取工件坐标系 |
| 13630 | `GetExToolCoordWithID(self, id)` | 根据编号获取外部工具坐标系 |
| 13655 | `GetExAxisCoordWithID(self, id)` | 根据编号获取扩展轴坐标系 |
| 13681 | `GetTargetPayloadWithID(self, id)` | 根据编号获取负载质量及质心 |
| 13705 | `GetCurToolCoord(self)` | 获取当前工具坐标系 |
| 13721 | `GetCurWObjCoord(self)` | 获取当前工件坐标系 |
| 13737 | `GetCurExToolCoord(self)` | 获取当前外部工具坐标系 |
| 13753 | `GetCurExAxisCoord(self)` | 获取当前扩展轴坐标系 |
| 13776 | `CustomWeaveSetPara(self, id, pointNum, point, stayTime, frequency, incStayType, stationary)` | 设置自定义摆动参数 |
| 13814 | `CustomWeaveGetPara(self, id)` | 获取自定义摆动参数 |
| 13859 | `KernelUpgrade(self, filePath)` | 机器人操作系统升级(LA控制箱) |
| 13886 | `GetKernelUpgradeResult(self)` | 获取机器人操作系统升级结果(LA控制箱) |
| 13911 | `JointSensitivityEnable(self, status)` | 关节扭矩传感器灵敏度标定功能开启 |
| 13933 | `JointSensitivityCalibration(self)` | 获取关节扭矩传感器灵敏度标定结果 |
| 13955 | `JointSensitivityCollect(self)` | 关节扭矩传感器灵敏度数据采集 |
| 13975 | `MotionQueueClear(self)` | 清空运动指令队列 |
| 14002 | `GetSlavePortErrCounter(self)` | 获取机器人8个从站端口错误帧数 |
| 14039 | `SlavePortErrCounterClear(self, slaveID)` | 从站端口错误帧清零 |
| 14060 | `SetVelFeedForwardRatio(self, radio)` | 设置各轴速度前馈系数 |
| 14081 | `GetVelFeedForwardRatio(self)` | 获取各轴速度前馈系数 |
| 14103 | `RobotMCULogCollect(self)` | 机器人MCU日志生成 |
| 14139 | `MoveToIntersectLineStart(self, mainPoint, piecePoint, tool, wobj, vel, acc, ovl, oacc, moveType, mainExaxisPos=[[0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0]], pieceExaxisPos=[[0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0]], extAxisFlag=0, exaxisPos=[0.0, 0.0, 0.0, 0.0], moveDirection=0, offset=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0])` | 移动到相贯线起始点 |
| 14238 | `MoveIntersectLine(self, mainPoint, piecePoint, tool, wobj, vel, acc, ovl, oacc, moveDirection, mainExaxisPos=[[0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0]], pieceExaxisPos=[[0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0]], extAxisFlag=0, exaxisPos=[[0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0]], offset=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0])` | 相贯线运动 |
| 14330 | `JointHysteresisError(self)` | 获取关节扭矩传感器迟滞误差 |
| 14354 | `JointRepeatability(self)` | 获取关节扭矩传感器重复精度 |
| 14382 | `SetAdmittanceParams(self, M, B, K, threshold, sensitivity, setZeroFlag)` | 设置关节力传感器参数 |
