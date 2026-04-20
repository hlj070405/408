"""
知识点树种子脚本
用法: cd backend && python -m scripts.seed_knowledge_tree
"""
import asyncio
import sys
from pathlib import Path

# Windows 修复：使用 Selector 事件循环
try:
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
except Exception:
    pass

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.database import async_session, engine, Base
from sqlalchemy import text

# 按科目分类的知识点树
KNOWLEDGE_TREE = [
    # ========== 数据结构 ==========
    {
        "subject": "ds",
        "code": "ds",
        "name": "数据结构",
        "description": "计算机科学的基础，研究数据的逻辑结构和物理结构以及它们之间的操作",
        "sort_order": 1,
        "children": [
            {
                "code": "ds.1", "name": "第一章 线性表", "description": "线性表的顺序存储和链式存储",
                "sort_order": 1,
                "children": [
                    {"code": "ds.1.1", "name": "线性表的定义与基本操作", "description": "线性表的抽象数据类型", "sort_order": 1},
                    {"code": "ds.1.2", "name": "顺序表", "description": "顺序存储结构的实现，增删改查操作", "sort_order": 2},
                    {"code": "ds.1.3", "name": "单链表", "description": "链式存储，单指针，头结点", "sort_order": 3},
                    {"code": "ds.1.4", "name": "双链表", "description": "双向链式存储，前驱指针", "sort_order": 4},
                    {"code": "ds.1.5", "name": "循环链表", "description": "尾结点指针指向头结点", "sort_order": 5},
                    {"code": "ds.1.6", "name": "静态链表", "description": "数组模拟链表", "sort_order": 6},
                ],
            },
            {
                "code": "ds.2", "name": "第二章 栈和队列", "description": "受限线性表，栈 FILO，队列 FIFO",
                "sort_order": 2,
                "children": [
                    {"code": "ds.2.1", "name": "栈的基本概念", "description": "栈顶、栈底、空栈、LIFO 特性", "sort_order": 1},
                    {"code": "ds.2.2", "name": "顺序栈", "description": "顺序存储的栈，双向栈", "sort_order": 2},
                    {"code": "ds.2.3", "name": "链栈", "description": "链式存储的栈", "sort_order": 3},
                    {"code": "ds.2.4", "name": "栈的应用：表达式求值", "description": "中缀转后缀，前缀表达式", "sort_order": 4},
                    {"code": "ds.2.5", "name": "栈的应用：递归", "description": "递归与栈的关系，递归调用栈", "sort_order": 5},
                    {"code": "ds.2.6", "name": "队列的基本概念", "description": "队首、队尾、FIFO 特性", "sort_order": 6},
                    {"code": "ds.2.7", "name": "顺序队列与循环队列", "description": "循环队列解决假溢出", "sort_order": 7},
                    {"code": "ds.2.8", "name": "链式队列", "description": "链式存储的队列", "sort_order": 8},
                ],
            },
            {
                "code": "ds.3", "name": "第三章 树和二叉树", "description": "树形结构，二叉树及其遍历",
                "sort_order": 3,
                "children": [
                    {"code": "ds.3.1", "name": "树的基本概念", "description": "结点、度、深度、树的高度", "sort_order": 1},
                    {"code": "ds.3.2", "name": "二叉树", "description": "满二叉树、完全二叉树、性质", "sort_order": 2},
                    {"code": "ds.3.3", "name": "二叉树遍历", "description": "先序/中序/后序遍历（递归与非递归）", "sort_order": 3},
                    {"code": "ds.3.4", "name": "线索二叉树", "description": "前驱后继线索化", "sort_order": 4},
                    {"code": "ds.3.5", "name": "树、森林与二叉树的转换", "description": "孩子兄弟表示法", "sort_order": 5},
                    {"code": "ds.3.6", "name": "哈夫曼树与哈夫曼编码", "description": "最优二叉树，编码压缩", "sort_order": 6},
                ],
            },
            {
                "code": "ds.4", "name": "第四章 图", "description": "图的存储、遍历、最短路径",
                "sort_order": 4,
                "children": [
                    {"code": "ds.4.1", "name": "图的基本概念", "description": "有向图、无向图、顶点和边", "sort_order": 1},
                    {"code": "ds.4.2", "name": "图的存储：邻接矩阵", "description": "矩阵存储，适合稠密图", "sort_order": 2},
                    {"code": "ds.4.3", "name": "图的存储：邻接表", "description": "链表存储，适合稀疏图", "sort_order": 3},
                    {"code": "ds.4.4", "name": "图的遍历：BFS", "description": "广度优先搜索，队列实现", "sort_order": 4},
                    {"code": "ds.4.5", "name": "图的遍历：DFS", "description": "深度优先搜索，递归/栈实现", "sort_order": 5},
                    {"code": "ds.4.6", "name": "最小生成树", "description": "Prim 算法、Kruskal 算法", "sort_order": 6},
                    {"code": "ds.4.7", "name": "最短路径：Dijkstra", "description": "单源最短路径，贪心算法", "sort_order": 7},
                    {"code": "ds.4.8", "name": "最短路径：Floyd", "description": "每对顶点最短路径，动态规划", "sort_order": 8},
                ],
            },
            {
                "code": "ds.5", "name": "第五章 查找", "description": "各种查找算法",
                "sort_order": 5,
                "children": [
                    {"code": "ds.5.1", "name": "顺序查找", "description": "线性查找，折半查找前提", "sort_order": 1},
                    {"code": "ds.5.2", "name": "折半查找", "description": "二分查找，仅适用于有序顺序表", "sort_order": 2},
                    {"code": "ds.5.3", "name": "分块查找", "description": "块内无序、块间有序", "sort_order": 3},
                    {"code": "ds.5.4", "name": "二叉排序树（BST）", "description": "左小右大，插入删除搜索", "sort_order": 4},
                    {"code": "ds.5.5", "name": "平衡二叉树（AVL）", "description": "左右子树高度差≤1，旋转操作", "sort_order": 5},
                    {"code": "ds.5.6", "name": "B树与B+树", "description": "多路平衡查找树，数据库索引", "sort_order": 6},
                    {"code": "ds.5.7", "name": "散列表", "description": "哈希表，冲突处理：开放地址法、链地址法", "sort_order": 7},
                ],
            },
            {
                "code": "ds.6", "name": "第六章 排序", "description": "内部排序算法",
                "sort_order": 6,
                "children": [
                    {"code": "ds.6.1", "name": "内部排序概述", "description": "排序稳定性、内排外排", "sort_order": 1},
                    {"code": "ds.6.2", "name": "插入排序", "description": "直接插入排序，折半插入排序", "sort_order": 2},
                    {"code": "ds.6.3", "name": "希尔排序", "description": "缩小增量排序", "sort_order": 3},
                    {"code": "ds.6.4", "name": "交换排序：冒泡排序", "description": "相邻交换，稳定", "sort_order": 4},
                    {"code": "ds.6.5", "name": "交换排序：快速排序", "description": "分治，递归partition", "sort_order": 5},
                    {"code": "ds.6.6", "name": "选择排序", "description": "简单选择排序，树形选择排序", "sort_order": 6},
                    {"code": "ds.6.7", "name": "堆排序", "description": "大根堆/小根堆，建堆、调整", "sort_order": 7},
                    {"code": "ds.6.8", "name": "归并排序", "description": "2路归并，稳定", "sort_order": 8},
                    {"code": "ds.6.9", "name": "基数排序", "description": "桶排序，多关键字排序", "sort_order": 9},
                    {"code": "ds.6.10", "name": "外部排序", "description": "多路归并，置换选择排序", "sort_order": 10},
                ],
            },
        ],
    },

    # ========== 计算机组成原理 ==========
    {
        "subject": "co",
        "code": "co",
        "name": "计算机组成原理",
        "description": "计算机硬件系统的组成、工作原理和结构",
        "sort_order": 2,
        "children": [
            {
                "code": "co.1", "name": "第一章 数据表示", "description": "数制转换、定点数、浮点数、BCD码",
                "sort_order": 1,
                "children": [
                    {"code": "co.1.1", "name": "数制与转换", "description": "二进制、八进制、十六进制及相互转换", "sort_order": 1},
                    {"code": "co.1.2", "name": "定点数的表示", "description": "原码、反码、补码、移码", "sort_order": 2},
                    {"code": "co.1.3", "name": "定点数运算", "description": "补码加减法，溢出判断", "sort_order": 3},
                    {"code": "co.1.4", "name": "浮点数表示", "description": "IEEE 754 单精度/双精度", "sort_order": 4},
                    {"code": "co.1.5", "name": "浮点数运算", "description": "加减运算，对阶/尾数求和/规格化", "sort_order": 5},
                ],
            },
            {
                "code": "co.2", "name": "第二章 运算器", "description": "ALU、定点运算、浮点运算",
                "sort_order": 2,
                "children": [
                    {"code": "co.2.1", "name": "ALU 的结构", "description": "算术逻辑单元，进位链", "sort_order": 1},
                    {"code": "co.2.2", "name": "定点乘法", "description": "原码乘法，补码乘法（Booth算法）", "sort_order": 2},
                    {"code": "co.2.3", "name": "定点除法", "description": "原码除法，恢复余数法，加减交替法", "sort_order": 3},
                    {"code": "co.2.4", "name": "浮点运算", "description": "浮点运算器", "sort_order": 4},
                ],
            },
            {
                "code": "co.3", "name": "第三章 存储系统", "description": "存储器层次结构，Cache，虚拟存储器",
                "sort_order": 3,
                "children": [
                    {"code": "co.3.1", "name": "存储器的层次结构", "description": "寄存器-Cache-主存-外存", "sort_order": 1},
                    {"code": "co.3.2", "name": "主存储器", "description": "RAM/ROM，地址译码", "sort_order": 2},
                    {"code": "co.3.3", "name": "Cache 基础", "description": "映射方式（直接/全相联/组相联）", "sort_order": 3},
                    {"code": "co.3.4", "name": "Cache 置换算法", "description": "FIFO、LRU、随机", "sort_order": 4},
                    {"code": "co.3.5", "name": "Cache 写策略", "description": "写直达（write-through）、写回（write-back）", "sort_order": 5},
                    {"code": "co.3.6", "name": "虚拟存储器", "description": "页式、段式、段页式，TLB", "sort_order": 6},
                ],
            },
            {
                "code": "co.4", "name": "第四章 指令系统", "description": "指令格式、寻址方式、CISC与RISC",
                "sort_order": 4,
                "children": [
                    {"code": "co.4.1", "name": "指令格式", "description": "零地址、一地址、二地址指令", "sort_order": 1},
                    {"code": "co.4.2", "name": "寻址方式", "description": "立即/直接/间接/寄存器/相对/基址/变址寻址", "sort_order": 2},
                    {"code": "co.4.3", "name": "CISC 与 RISC", "description": "复杂指令集与精简指令集对比", "sort_order": 3},
                ],
            },
            {
                "code": "co.5", "name": "第五章 中央处理器", "description": "CPU结构，指令周期，流水线",
                "sort_order": 5,
                "children": [
                    {"code": "co.5.1", "name": "CPU 的组成", "description": "运算器、控制器、寄存器组", "sort_order": 1},
                    {"code": "co.5.2", "name": "指令周期", "description": "取指周期、执行周期，中断周期", "sort_order": 2},
                    {"code": "co.5.3", "name": "数据通路", "description": "寄存器之间、寄存器-ALU 之间数据传输", "sort_order": 3},
                    {"code": "co.5.4", "name": "控制器", "description": "硬布线控制器、微程序控制器", "sort_order": 4},
                    {"code": "co.5.5", "name": "指令流水线", "description": "流水线的结构、时空图、性能指标", "sort_order": 5},
                    {"code": "co.5.6", "name": "流水线冲突", "description": "结构冲突、数据冲突、控制冲突", "sort_order": 6},
                ],
            },
            {
                "code": "co.6", "name": "第六章 总线与 I/O", "description": "总线系统，I/O方式，中断",
                "sort_order": 6,
                "children": [
                    {"code": "co.6.1", "name": "总线系统", "description": "总线分类，总线仲裁，总线操作时序", "sort_order": 1},
                    {"code": "co.6.2", "name": "I/O 系统", "description": "I/O 接口，I/O 端口编址", "sort_order": 2},
                    {"code": "co.6.3", "name": "程序查询方式", "description": "查询方式，效率低", "sort_order": 3},
                    {"code": "co.6.4", "name": "中断方式", "description": "中断过程，向量中断，多重中断", "sort_order": 4},
                    {"code": "co.6.5", "name": "DMA 方式", "description": "DMA 过程，三种传输方式", "sort_order": 5},
                ],
            },
        ],
    },

    # ========== 操作系统 ==========
    {
        "subject": "os",
        "code": "os",
        "name": "操作系统",
        "description": "计算机系统软件，管理硬件资源、提供公共服务",
        "sort_order": 3,
        "children": [
            {
                "code": "os.1", "name": "第一章 操作系统概述", "description": "OS 概念、功能、分类",
                "sort_order": 1,
                "children": [
                    {"code": "os.1.1", "name": "操作系统的概念", "description": "作为用户与硬件的接口", "sort_order": 1},
                    {"code": "os.1.2", "name": "操作系统的功能", "description": "资源管理、提供服务", "sort_order": 2},
                    {"code": "os.1.3", "name": "操作系统分类", "description": "批处理/分时/实时/网络/分布式", "sort_order": 3},
                    {"code": "os.1.4", "name": "内核与中断", "description": "特权模式、系统调用", "sort_order": 4},
                ],
            },
            {
                "code": "os.2", "name": "第二章 进程与线程", "description": "进程描述、调度、同步与通信",
                "sort_order": 2,
                "children": [
                    {"code": "os.2.1", "name": "进程的概念", "description": "PCB、进程状态转换图", "sort_order": 1},
                    {"code": "os.2.2", "name": "进程调度", "description": "调度算法：FCFS/SJF/RR/优先级/多级反馈队列", "sort_order": 2},
                    {"code": "os.2.3", "name": "进程同步", "description": "临界区、信号量、管程", "sort_order": 3},
                    {"code": "os.2.4", "name": "进程通信", "description": "共享存储、消息传递、管道", "sort_order": 4},
                    {"code": "os.2.5", "name": "线程的概念", "description": "线程与进程的区别，线程库", "sort_order": 5},
                ],
            },
            {
                "code": "os.3", "name": "第三章 处理机调度", "description": "调度算法、死锁",
                "sort_order": 3,
                "children": [
                    {"code": "os.3.1", "name": "调度层次", "description": "高级/中级/低级调度", "sort_order": 1},
                    {"code": "os.3.2", "name": "经典调度算法", "description": "先来先服务、短作业优先、优先级、时间片轮转", "sort_order": 2},
                    {"code": "os.3.3", "name": "实时调度", "description": "EDF、RM 算法", "sort_order": 3},
                    {"code": "os.3.4", "name": "死锁概念", "description": "死锁的定义、必要条件", "sort_order": 4},
                    {"code": "os.3.5", "name": "死锁处理", "description": "预防、避免（银行家）、检测与解除", "sort_order": 5},
                ],
            },
            {
                "code": "os.4", "name": "第四章 存储器管理", "description": "连续分配、分页、分段、虚拟内存",
                "sort_order": 4,
                "children": [
                    {"code": "os.4.1", "name": "连续内存分配", "description": "单一连续、固定分区、动态分区", "sort_order": 1},
                    {"code": "os.4.2", "name": "动态分区分配算法", "description": "首次适配、循环首次适配、最佳适配、最差适配", "sort_order": 2},
                    {"code": "os.4.3", "name": "分页存储管理", "description": "页表结构、地址变换机构", "sort_order": 3},
                    {"code": "os.4.4", "name": "分段存储管理", "description": "段表、段页式", "sort_order": 4},
                    {"code": "os.4.5", "name": "虚拟存储器", "description": "请求分页、页面置换算法", "sort_order": 5},
                    {"code": "os.4.6", "name": "页面置换算法", "description": "OPT/FIFO/LRU/CLOCK（改进型）", "sort_order": 6},
                    {"code": "os.4.7", "name": "工作集与抖动", "description": "Belady 异常", "sort_order": 7},
                ],
            },
            {
                "code": "os.5", "name": "第五章 文件管理", "description": "文件系统、文件操作、磁盘管理",
                "sort_order": 5,
                "children": [
                    {"code": "os.5.1", "name": "文件概念", "description": "文件逻辑结构、存取方式", "sort_order": 1},
                    {"code": "os.5.2", "name": "目录结构", "description": "单级、两级、树形、图形目录", "sort_order": 2},
                    {"code": "os.5.3", "name": "文件系统实现", "description": "连续分配、链接分配、索引分配", "sort_order": 3},
                    {"code": "os.5.4", "name": "磁盘调度", "description": "FCFS/SSTF/SCAN/C-SCAN/Look 算法", "sort_order": 4},
                ],
            },
            {
                "code": "os.6", "name": "第六章 设备管理", "description": "I/O 系统、Spooling、缓冲区",
                "sort_order": 6,
                "children": [
                    {"code": "os.6.1", "name": "I/O 设备分类", "description": "块设备、字符设备", "sort_order": 1},
                    {"code": "os.6.2", "name": "I/O 控制方式", "description": "程序直接控制、中断、DMA、通道", "sort_order": 2},
                    {"code": "os.6.3", "name": "Spooling 技术", "description": "假脱机，打印机共享", "sort_order": 3},
                    {"code": "os.6.4", "name": "缓冲区管理", "description": "单缓冲、双缓冲、循环缓冲、缓冲池", "sort_order": 4},
                ],
            },
        ],
    },

    # ========== 计算机网络 ==========
    {
        "subject": "cn",
        "code": "cn",
        "name": "计算机网络",
        "description": "计算机网络的体系结构、协议与数据传输",
        "sort_order": 4,
        "children": [
            {
                "code": "cn.1", "name": "第一章 计算机网络体系结构", "description": "分层模型、OSI、TCP/IP",
                "sort_order": 1,
                "children": [
                    {"code": "cn.1.1", "name": "计算机网络概述", "description": "组成、分类、性能指标", "sort_order": 1},
                    {"code": "cn.1.2", "name": "分层架构", "description": "协议、接口、服务", "sort_order": 2},
                    {"code": "cn.1.3", "name": "OSI 参考模型", "description": "7 层结构及各层功能", "sort_order": 3},
                    {"code": "cn.1.4", "name": "TCP/IP 模型", "description": "4 层结构，与 OSI 对比", "sort_order": 4},
                ],
            },
            {
                "code": "cn.2", "name": "第二章 物理层", "description": "传输介质、数据通信基础",
                "sort_order": 2,
                "children": [
                    {"code": "cn.2.1", "name": "物理层基本概念", "description": "机械特性、电气特性、功能特性", "sort_order": 1},
                    {"code": "cn.2.2", "name": "传输介质", "description": "双绞线、光纤、无线", "sort_order": 2},
                    {"code": "cn.2.3", "name": "数据通信基础", "description": "奈奎斯特准则、香农定理", "sort_order": 3},
                    {"code": "cn.2.4", "name": "编码与调制", "description": "曼彻斯特编码、差分曼彻斯特编码", "sort_order": 4},
                    {"code": "cn.2.5", "name": "电路交换、报文交换、分组交换", "description": "三种交换方式对比", "sort_order": 5},
                ],
            },
            {
                "code": "cn.3", "name": "第三章 数据链路层", "description": "帧封装、可靠传输、MAC地址",
                "sort_order": 3,
                "children": [
                    {"code": "cn.3.1", "name": "数据链路层功能", "description": "封装成帧、透明传输、差错检测", "sort_order": 1},
                    {"code": "cn.3.2", "name": "差错控制", "description": "CRC 循环冗余码", "sort_order": 2},
                    {"code": "cn.3.3", "name": "可靠传输", "description": "停止-等待协议、后退 N 帧、选择重传", "sort_order": 3},
                    {"code": "cn.3.4", "name": "介质访问控制", "description": "CSMA/CD、CSMA/CA", "sort_order": 4},
                    {"code": "cn.3.5", "name": "MAC 地址与交换机", "description": "以太网交换机、生成树协议", "sort_order": 5},
                ],
            },
            {
                "code": "cn.4", "name": "第四章 网络层", "description": "IP 协议、路由算法、IPv6",
                "sort_order": 4,
                "children": [
                    {"code": "cn.4.1", "name": "网络层功能", "description": "路由转发、拥塞控制", "sort_order": 1},
                    {"code": "cn.4.2", "name": "IP 协议", "description": "IP 数据报格式、分片与重组", "sort_order": 2},
                    {"code": "cn.4.3", "name": "IP 地址与子网划分", "description": "分类 IP、子网掩码、CIDR", "sort_order": 3},
                    {"code": "cn.4.4", "name": "ARP 协议", "description": "地址解析协议", "sort_order": 4},
                    {"code": "cn.4.5", "name": "ICMP 协议", "description": "差错报告、询问报文", "sort_order": 5},
                    {"code": "cn.4.6", "name": "路由算法", "description": "距离向量（RIP）、链路状态（OSPF）", "sort_order": 6},
                    {"code": "cn.4.7", "name": "IPv6", "description": "128 位地址，改进特性", "sort_order": 7},
                ],
            },
            {
                "code": "cn.5", "name": "第五章 传输层", "description": "TCP、UDP、可靠传输",
                "sort_order": 5,
                "children": [
                    {"code": "cn.5.1", "name": "传输层功能", "description": "端到端通信、端口号、复用分用", "sort_order": 1},
                    {"code": "cn.5.2", "name": "UDP 协议", "description": "无连接、8 字节首部", "sort_order": 2},
                    {"code": "cn.5.3", "name": "TCP 协议", "description": "面向连接、可靠传输", "sort_order": 3},
                    {"code": "cn.5.4", "name": "TCP 连接管理", "description": "三次握手、四次挥手", "sort_order": 4},
                    {"code": "cn.5.5", "name": "TCP 可靠传输", "description": "序号、确认、超时重传", "sort_order": 5},
                    {"code": "cn.5.6", "name": "TCP 流量控制", "description": "滑动窗口、接收窗口", "sort_order": 6},
                    {"code": "cn.5.7", "name": "TCP 拥塞控制", "description": "慢启动、拥塞避免、快重传、快恢复", "sort_order": 7},
                ],
            },
            {
                "code": "cn.6", "name": "第六章 应用层", "description": "DNS、HTTP、FTP、SMTP",
                "sort_order": 6,
                "children": [
                    {"code": "cn.6.1", "name": "DNS 系统", "description": "域名结构、递归/迭代查询", "sort_order": 1},
                    {"code": "cn.6.2", "name": "HTTP 协议", "description": "无状态、请求/响应报文、持久连接", "sort_order": 2},
                    {"code": "cn.6.3", "name": "FTP 协议", "description": "控制连接与数据连接（主动/被动模式）", "sort_order": 3},
                    {"code": "cn.6.4", "name": "电子邮件", "description": "SMTP、POP3、IMAP", "sort_order": 4},
                    {"code": "cn.6.5", "name": "DHCP 协议", "description": "动态主机配置协议", "sort_order": 5},
                ],
            },
        ],
    },
]


async def _insert_nodes(session, nodes: list[dict], parent_id=None, subject: str = None) -> list[int]:
    """递归插入知识点节点，返回 id 列表。subject 从顶层节点向下传播。"""
    from app.modules.quiz.models import KnowledgePoint, Subject

    ids = []
    for node in nodes:
        # 子节点如果没有 subject，则继承父节点的 subject
        node_subject = node.get("subject") or subject
        kp = KnowledgePoint(
            subject=Subject(node_subject),
            parent_id=parent_id,
            code=node["code"],
            name=node["name"],
            description=node.get("description"),
            sort_order=node.get("sort_order", 0),
        )
        session.add(kp)
        await session.flush()  # 获取 id
        ids.append(kp.id)

        if "children" in node and node["children"]:
            child_ids = await _insert_nodes(session, node["children"], kp.id, node_subject)
        else:
            child_ids = []
    return ids


async def seed():
    print("开始初始化知识点树...")
    async with async_session() as db:
        # 检查是否已有数据
        from sqlalchemy import select, func
        from app.modules.quiz.models import KnowledgePoint

        result = await db.execute(select(func.count(KnowledgePoint.id)))
        count = result.scalar()
        if count and count > 0:
            print(f"知识点树已有 {count} 个节点，跳过初始化。")
            return

        total = 0
        for subject_tree in KNOWLEDGE_TREE:
            ids = await _insert_nodes(db, [subject_tree])
            total += len(ids)
            subject_val = subject_tree["subject"]
            print(f"  已导入科目 {subject_tree['name']}，共 {len(ids)} 个节点")

        await db.commit()
        print(f"知识点树初始化完成，共 {total} 个节点。")


if __name__ == "__main__":
    asyncio.run(seed())
