# 2011年全国硕士研究生人学统一考试计算机科学与技术学科联考计算机学科专业基础综合试题

# 一、单项选择题（ $_ { 1 \sim 4 0 }$ 小题，每小题2分，共80分。下列每小题给出的四个选项中，只有一项符合题目要求）

1.设 $_ n$ 是描述问题规模的非负整数，下面程序片段的时间复杂度是 。$\mathbf { x } = 2$ ;while $\times < n / 2 )$ $\mathbf { x } { = } 2 ^ { \star } \mathbf { x }$ ;

A. ${ \mathrm { O } } ( \log _ { 2 } n )$ B. 0(n) C. O(nlog2n) D. ${ \mathsf { O } } ( n ^ { 2 } )$

2．元素a,b,c,d,e依次进入初始为空的栈中，若元素进栈后可停留、可出栈，直到所有元素都出栈，则在所有可能的出栈序列中，以元素d开头的序列个数是 。

A. 3 B.4 C.5 D.6

3．已知循环队列存储在一维数组A[...n-1]中，且队列非空时 front 和 rear 分别指向队头元素和队尾元素。若初始时队列为空，且要求第1个进入队列的元素存储在A[0]处，则初始时 front和rear 的值分别是 。

A.0,0 B. 0,n-1 C. n-1,0 D. n-1,n-1

4．若一棵完全二叉树有768个结点，则该二叉树中叶结点的个数是

A. 257 B. 258 C. 384 D.38:

5．若一棵二叉树的前序遍历序列和后序遍历序列分别为1,2,3,4和4,3,2,1，则该二叉树的中序遍历序列不会是 。

A. 1,2,3,4 B. 2,3,4,1 C. 3,2,4,1 D. 4,3,2,1.

6．已知一棵有 2011个结点的树，其叶结点个数为116，该树对应的二叉树中无右孩子的结点个数是 。

A. 115 B. 116 C. 1895 D. 1896

7．对于下列关键字序列，不可能构成某二叉排序树中一条查找路径的序列是

A. 95,22,91,24,94, 71 B. 92,20,91,34,88,35   
C. 21,89,77,29,36,38 D. 12,25,71,68,33,34

8．下列关于图的叙述中，正确的是

I．回路是简单路径II．存储稀疏图，用邻接矩阵比邻接表更省空间III．若有向图中存在拓扑序列，则该图不存在回路

A.仅I B.仅I、I c.仅II D.仅I、HI

9．为提高散列（Hash）表的查找效率，可以采取的正确措施是_

I．增大装填（载）因子I．设计冲突（碰撞）少的散列函数

III．处理冲突（碰撞）时避免产生聚集（堆积）现象

A.仅I B.仅I C.仅I、I ·D.仅I、Ⅲ

10．为实现快速排序算法，待排序序列宜采用的存储方式是 。

A．顺序存储 B．散列存储 C．链式存储 D．索引存储

11．已知序列25,13,10,12,9是大根堆，在序列尾部插入新元素18，将其再调整为大根堆，调整过程中元素之间进行的比较次数是_ 。

A.1 B.2 C.4 D.5

12．下列选项中，描述浮点数操作速度指标的是 。

A. MIPS B. CPI C. IPC D． MFLOPS

13．float型数据通常用 IEEE754单精度浮点数格式表示。若编译器将float型变量 $\mathbf { x }$ 分配到一个 32位浮点寄存器 FR1中，且 ${ \bf x } = - 8 . 2 5$ ，则FR1的内容是 。

A．C1040000H B．C2420000H C．C1840000H D．C1C2 0000H

14．下列各类存储器中，不采用随机存取方式的是 。

A.EPROM B.CDROM C. DRAM D. SRAM

15．某计算机存储器按字节编址，主存地址空间大小为64MB，现用 $4 { \bf M } { \bf B } { \bf \times } { \bf 8 }$ 位的RAM芯片组成32MB的主存储器，则存储器地址寄存器MAR的位数至少是 。

A.22位 B.23位 C.25位 D.26位

16.偏移寻址通过将某个寄存器内容与一个形式地址相加而生成有效地址。下列寻址方式中：不属于偏移寻址方式的是

A．间接寻址 B．基址寻址 C．相对寻址 D．变址寻址

17．某机器有一个标志寄存器，其中有进位/借位标志CF、零标志 ZF、符号标志 SF 和溢出标志OF，条件转移指令bgt（无符号整数比较大于时转移）的转移条件是 。

A. $\mathrm { C F } + \mathrm { O F } = 1$ B. $\overline { { \mathsf { S F } } } + Z \mathbf { F } = 1$ c. $\mathrm { C F } { + } \mathrm { Z F } = 1$ D. $\mathbf { C F } { + } \mathbf { S F } = 1$

18．下列给出的指令系统特点中，有利于实现指令流水线的是 。

I．指令格式规整且长度一致 II．指令和数据按边界对齐存方

III．只有Load/Store 指令才能对操作数进行存储访问

A.仅I、I B．仅I、II C.仅I、III D.I、II、II

19．假定不采用Cache和指令预取技术，且机器处于“开中断”状态。在下列有关指令执行的叙述中，错误的是 。

A．每个指令周期中CPU都至少访问内存一次B．每个指令周期一定大于等于一个CPU 时钟周期C．空操作指令的指令周期中任何寄存器的内容都不会被改变D．当前程序在每条指令执行结束时都可能被外部中断打断

20．在系统总线的数据线上，不可能传输的是 。

A．指令 B．操作数C．握手（应答）信号 D．中断类型号

21．某计算机有五级中断 ${ \mathrm { L } } _ { 4 } { \sim } { \mathrm { L } } _ { 0 }$ ，中断屏蔽字为 $\mathbf { M _ { 4 } M _ { 3 } M _ { 2 } M _ { 1 } M _ { 0 } }$ ， ${ \bf M } _ { i } = 1$ $\langle 0 { \leqslant } i { \leqslant } 4 \rangle$ ）表示对$\mathbf { L } _ { i }$ 级中断进行屏蔽。若中断响应优先级从高到低的顺序是 $\mathrm { L } _ { 4 } {  } \mathrm { L } _ { 0 } {  } \mathrm { L } _ { 2 } {  } \mathrm { L } _ { 1 } {  } \mathrm { L } _ { 3 }$ ，则 ${ \mathrm { L } } _ { 1 }$ 的中断处理程序中设置的中断屏蔽字是 。

2011年全国硕士研究生入学统一考试计算机科学与技术学科联考计算机学科专业基础综合试题

A.11110 B.01101   
C. 00011 D.01010

22．某计算机处理器主频为 ${ 5 0 } \mathbf { M } \mathbf { H } \mathbf { z }$ ，采用定时查询方式控制设备A的I/O，查询程序运行一次所用的时钟周期数至少为500。在设备A工作期间，为保证数据不丢失，每秒需对其查询至少200 次，则CPU用于设备A的I/O 的时间占整个CPU时间的百分比至少是_ _0

A. $0 . 0 2 \%$ B. $0 . 0 5 \%$   
C. $0 . 2 0 \%$ D. $0 . 5 0 \%$

23．下列选项中，满足短任务优先且不会发生饥饿现象的调度算法是

A．先来先服务 B．高响应比优先C．时间片轮转 D．非抢占式短任务优先

24．下列选项中，在用户态执行的是 。

A．命令解释程序 B．缺页处理程序C．进程调度程序 D．时钟中断处理程序

25．在支持多线程的系统中，进程P创建的若干线程不能共享的是.

A．进程P的代码段 B．进程P中打开的文件C．进程P的全局变量 D．进程P中某线程的栈指针

26．用户程序发出磁盘I/O请求后，系统的正确处理流程是 0

A．用户程序 $\twoheadrightarrow$ 系统调用处理程序 $\twoheadrightarrow$ 中断处理程序 $\twoheadrightarrow$ 设备驱动程序B．用户程序 $\twoheadrightarrow$ 系统调用处理程序 $\twoheadrightarrow$ 设备驱动程序 $\twoheadrightarrow$ 中断处理程序C．用户程序 $\twoheadrightarrow$ 设备驱动程序 $\twoheadrightarrow$ 系统调用处理程序 $\twoheadrightarrow$ 中断处理程序D．用户程序 $\twoheadrightarrow$ 设备驱动程序 $\twoheadrightarrow$ 中断处理程序 $\twoheadrightarrow$ 系统调用处理程序

27．某时刻进程的资源使用情况如下表所示。

<table><tr><td rowspan=2 colspan=1>进程</td><td rowspan=1 colspan=3>已分配资源</td><td rowspan=1 colspan=3>尚需分配</td><td rowspan=1 colspan=3>可用资源</td></tr><tr><td rowspan=1 colspan=1>R1</td><td rowspan=1 colspan=1>R2</td><td rowspan=1 colspan=1>R3</td><td rowspan=1 colspan=1>R1</td><td rowspan=1 colspan=1>R2</td><td rowspan=1 colspan=1>R3</td><td rowspan=1 colspan=1>R1</td><td rowspan=1 colspan=1>R2</td><td rowspan=1 colspan=1>R3</td></tr><tr><td rowspan=1 colspan=1>P1</td><td rowspan=1 colspan=1>2</td><td rowspan=1 colspan=1>0</td><td rowspan=1 colspan=1>0</td><td rowspan=1 colspan=1>0</td><td rowspan=1 colspan=1>0</td><td rowspan=1 colspan=1>1</td><td rowspan=4 colspan=1>0</td><td rowspan=4 colspan=1>2</td><td rowspan=4 colspan=1>1</td></tr><tr><td rowspan=1 colspan=1>P</td><td rowspan=1 colspan=1>1</td><td rowspan=1 colspan=1>2</td><td rowspan=1 colspan=1>0</td><td rowspan=1 colspan=1>1</td><td rowspan=1 colspan=1>3</td><td rowspan=1 colspan=1>2</td></tr><tr><td rowspan=1 colspan=1>P</td><td rowspan=1 colspan=1>0</td><td rowspan=1 colspan=1>1</td><td rowspan=1 colspan=1>1</td><td rowspan=1 colspan=1>1</td><td rowspan=1 colspan=1>3</td><td rowspan=1 colspan=1>1</td></tr><tr><td rowspan=1 colspan=1>P4</td><td rowspan=1 colspan=1>0</td><td rowspan=1 colspan=1>0</td><td rowspan=1 colspan=1>1</td><td rowspan=1 colspan=1>2</td><td rowspan=1 colspan=1>0</td><td rowspan=1 colspan=1>0</td></tr></table>

此时的安全序列是 。

A. $\mathbf { P } _ { 1 } , \mathbf { P } _ { 2 } , \mathbf { P } _ { 3 } , \mathbf { P } _ { 4 }$ B. $\mathbf { P } _ { 1 } , \mathbf { P } _ { 3 } , \mathbf { P } _ { 2 } , \mathbf { P } _ { 4 }$ C. $\mathbf { P } _ { 1 } , \mathbf { P } _ { 4 } , \mathbf { P } _ { 3 } , \mathbf { P } _ { 2 }$ D．不存在的

28．在缺页处理过程中，操作系统执行的操作可能是 。

I．修改页表 II．磁盘I/O. III．分配页框 A.仅I、II B.仅I c.仅Ⅲ D.I、Ⅱ和IⅢ

29．当系统发生抖动（thrashing）时，可以采取的有效措施是 。

I．撤销部分进程 II．增加磁盘交换区的容量

III．提高用户进程的优先级

A.仅I B.仅I C.仅II D.仅I、I

30．在虚拟内存管理中，地址变换机构将逻辑地址变换为物理地址，形成该逻辑地址的阶段是 。

A．编辑 B．编译 C．链接 D．装载

31．某文件占10个磁盘块，现要把该文件磁盘块逐个读入主存缓冲区，并送用户区进行分析，假设一个缓冲区与一个磁盘块大小相同，把一个磁盘块读入缓冲区的时间为 $1 0 0 \mu \mathbf { s }$ ，将缓冲区的数据传送到用户区的时间是 $5 0 \mu \ s$ ，CPU 对一块数据进行分析的时间为 $5 0 \mu \mathbf { s }$ 。在单缓冲区和双缓冲区结构下，读入并分析完该文件的时间分别是 。

A．1500μs、1000μs B. $1 5 5 0 \mu \mathbf { s }$ 、1100μsC. $1 5 5 0 \mu \ s$ 、 $1 5 5 0 \mu \mathbf { s }$ D．2000μs、2000μs

32．有两个并发执行的进程 ${ \bf P } _ { 1 }$ 和 ${ \bf P } _ { 2 }$ ，共享初值为1的变量 $\mathbf { x }$ 。 ${ \bf P } _ { 1 }$ 对 $\mathbf { x }$ 加1， ${ \bf P } _ { 2 }$ 对 $\mathbf { x }$ 减1。加1和减1操作的指令序列分别如下所示。

//加1操作 //减1操作load $\mathbb { R 1 } , \mathbb { x }$ //取 $\mathbf { x }$ 到寄存器R1中 load R2,xinc R1 decR2storex,R1//将R1的内容存入x store x,R2两个操作完成后， $\mathbf { x }$ 的值 。

![](images/62ce9fa4ad4beb9db039d42a88111361e085d9bfd5050eda56190b7e6b23ee47.jpg)

A．可能为-1或3 B．只能为1  
C．可能为0、1或2 D．可能为-1、0、1或2

33．TCP/IP参考模型的网络层提供的是 。

A．无连接不可靠的数据报服务 B．无连接可靠的数据报服务C．有连接不可靠的虚电路服务 D．有连接可靠的虚电路服务

34.若某通信链路的数据传输速率为2400bps,采用四相位调制，则该链路的波特率是 。

A．600波特 B．1200波特 C．4800波特 ·D．9600 波特

35．数据链路层采用选择重传协议（SR）传输数据，发送方已发送了 $0 { \sim } 3$ 号数据帧，现已收到1号帧的确认，而0、2号帧依次超时，则此时需要重传的帧数是 。

A.1 B.2 C.3 D.4

36．下列选项中，对正确接收到的数据帧进行确认的MAC协议是

A. CSMA B. CDMA C. CSMA/CD D. CSMA/CA

37．某网络拓扑如下图所示，路由器R1只有到达子网192.168.1.0/24的路由。为使R1可以将 IP 分组正确地路由到图中所有的子网，则在R1中需要增加的一条路由（目的网络，子网掩码,下一跳）是

![](images/19f78316e7f21a70abc752ed0240c388055f9aac616cbae08ff3f74c442f2ff2.jpg)

A. 192.168.2.0 255.255.255.128 192.168.1.1   
B. 192.168.2.0 255.255.255.0 192.168.1.1   
C. 192.168.2.0 255.255.255.128 192.168.1.2   
D. 192.168.2.0 255.255.255.0 192.168.1.2

38.在子网192.168.4.0/30中能接收目的地址为192.168.4.3的IP分组的最大主机数是 。

A.0 B.1 C.2 D.4

39．主机甲向主机乙发送一个（ $\mathbf { \nabla } \cdot \mathbf { S } \mathbf { Y } \mathbf { N } = 1$ ， $\mathtt { s e q } = 1 1 2 2 0$ ）的 TCP段，期望与主机乙建立TCP

2011年全国硕士研究生入学统一考试计算机科学与技术学科联考计算机学科专业基础综合试题连接，若主机乙接受该连接请求，则主机乙向主机甲发送的正确的TCP段可能是 。

A.( $\mathbf { S Y N } = 0$ ， $\mathbf { A C K } = 0$ ， $\mathtt { s e q } = 1 1 2 2 1$ ， $\mathbf { a c k } = 1 1 2 2 1 .$ ）B.( $\mathbf { S Y N } = 1$ ， $\mathbf { A C K } = 1$ ， $\mathtt { s e q } = 1 1 2 2 0$ ， $\mathbf { a c k } = 1 1 2 2 0 ,$ C. $( \mathbf { S Y N } = 1 , \mathbf { A C K } = 1 , \mathbf { s e q } , = 1 1 2 2 1 , \mathbf { a c k } = 1 1 2 2 1 )$ D.( $\mathbf { S Y N } = 0$ ， $\mathbf { A C K } = 0$ ， $\mathbf { s e q } = 1 1 2 2 0 , \mathrm { a c k } = 1 1 2 2 0 )$

40．主机甲与主机乙之间已建立一个TCP连接，主机甲向主机乙发送了3个连续的TCP段，分别包含300B、400B 和 500B的有效载荷，第3个段的序号为900。若主机乙仅正确接收到第1段和第3段，则主机乙发送给主机甲的确认序号是 。

A.300 B.500 C. 1200 D．1400

# 二、综合应用题（第 $4 1 { \sim } 4 7$ 小题，共70分)

41．（8分）已知有6个顶点（顶点编号为 $0 \sim 5$ ）的有向带权图G，其邻接矩阵 $A$ 为上三角矩阵，按行为主序（行优先）保存在如下的一维数组中。

<table><tr><td rowspan=1 colspan=1>4</td><td rowspan=1 colspan=1>6</td><td rowspan=1 colspan=1>8</td><td rowspan=1 colspan=1>8</td><td rowspan=1 colspan=1>8</td><td rowspan=1 colspan=1>5</td><td rowspan=1 colspan=1>8</td><td rowspan=1 colspan=1>8</td><td rowspan=1 colspan=1>8</td><td rowspan=1 colspan=1>4</td><td rowspan=1 colspan=1>3</td><td rowspan=1 colspan=1>8</td><td rowspan=1 colspan=1>8</td><td rowspan=1 colspan=1>3</td><td rowspan=1 colspan=1>3</td></tr></table>

要求：

（1）写出图G的邻接矩阵 $A$ 。

（2）画出有向带权图G。

（3）求图G的关键路径，并计算该关键路径的长度。

42．（15分）一个长度为 $L$ $( L { \geqslant } 1 )$ ）的升序序列S，处在第 $\lfloor { L } / { 2 } \rceil$ 个位置的数称为 S 的中位数。例如，若序列 $\mathrm { S } 1 = ( 1 1 , 1 3 , 1 5 , 1 7 , 1 9 )$ ，则 S1的中位数是15，两个序列的中位数是含它们所有元素的升序序列的中位数。例如，若 ${ \bf S } 2 = ( 2 , 4 , 6 , 8 , 2 0 )$ ，则 S1和 S2的中位数是11。现在有两个等长升序序列A和B，试设计一个在时间和空间两方面都尽可能高效的算法，找出两个序列A和B的中位数。要求：

（1）给出算法的基本设计思想。

（2）根据设计思想，采用C、 ${ \mathrm { C } } { \mathrm { + } } { \mathrm { + } }$ 或 Java语言描述算法，关键之处给出注释。

（3）说明你所设计算法的时间复杂度和空间复杂度。

43．（11分）假定在一个8位字长的计算机中运行如下C程序段：

unsigned intx=134； unsigned inty=246; int $\scriptstyle { \mathfrak { m } } = \mathbf { x }$   
int $\scriptstyle \mathtt { n } = \mathtt { y }$ ,   
unsigned int zl=x-y: unsigned int z2=x+y; intk1=m-n;   
int $k 2 = m + n$ ,

若编译器编译时将8个8位寄存器 ${ \bf R } 1 \sim { \bf R } 8$ 分别分配给变量x、y、m、n、zl、z2、k1 和 k2。请回答下列问题。（提示：带符号整数用补码表示。）

（1）执行上述程序段后，寄存器R1、R5和R6的内容分别是什么（用十六进制表示）？

（2）执行上述程序段后，变量 $\mathbf { m }$ 和 $\mathbf { k } 1$ 的值分别是多少（用十进制表示）？

（3）上述程序段涉及带符号整数加/减、无符号整数加/减运算，这四种运算能否利用同一个加法器辅助电路实现？简述理由。

（4）计算机内部如何判断带符号整数加/减运算的结果是否发生溢出？上述程序段中，哪些带

符号整数运算语句的执行结果会发生溢出？

44．（12分）某计算机存储器按字节编址，虚拟（逻辑）地址空间大小为16MB，主存（物理）地址空间大小为1MB，页面大小为4KB；Cache采用直接映射方式，共8行；主存与Cache之间交换的块大小为32B。系统运行到某一时刻时，页表的部分内容和Cache的部分内容分别如题44-a图、题44-b图所示，图中页框号及标记字段的内容为十六进制形式。

![](images/48912cff5eaeee95dd40bd86185df3cd6c7082d3d5fcd0a43dab420ecbd51dc7.jpg)  
题 $4 4 - a$ 图页表的部分内容

![](images/fa63293aad7f96593802558b4dc2e4d82bc8bd2a4c4d157ca287eea08b6ce49c.jpg)  
题 ${ 4 4 - b }$ 图Cache 的部分内容

请回答下列问题。

（1）虚拟地址共有几位，哪几位表示虚页号？物理地址共有几位，哪几位表示页框号（物理页  
号）？（2）使用物理地址访问Cache时，物理地址应划分成哪几个字段？要求说明每个字段的位数  
及在物理地址中的位置。（3）虚拟地址001C60H 所在的页面是否在主存中？若在主存中，则该虚拟地址对应的物理  
地址是什么？访问该地址时是否Cache命中？要求说明理由。（4）假定为该机配置一个四路组相联的 TLB共可存放8个页表项，若其当前内容（十六进  
制）如题44-c 图所示，则此时虚拟地址024BACH所在的页面是否存在主存中?.要求说明理由。

<table><tr><td>组 号</td><td>有效 位</td><td>标 记</td><td>页框 号</td><td></td><td>有效 位</td><td>标 记</td><td>页框 号</td><td>位</td><td>有效</td><td>标 记</td><td>页框 号</td><td></td><td>有效 位</td><td>标 记</td><td>页框 号</td></tr><tr><td>0</td><td>0</td><td>1</td><td>1</td><td></td><td>1</td><td>001</td><td>15</td><td></td><td>0</td><td>1</td><td>1</td><td></td><td>1</td><td>012</td><td>1F</td></tr><tr><td>1</td><td>1</td><td>013</td><td>2D</td><td></td><td>0</td><td>一</td><td>一</td><td></td><td>1</td><td>008</td><td>7E</td><td></td><td>0</td><td>1</td><td>1</td></tr></table>

45．（8分）某银行提供1个服务窗口和10个供顾客等待的座位。顾客到达银行时，若有空座位，则到取号机上领取一个号，等待叫号。取号机每次仅允许一位顾客使用。当营业员空闲时，通过叫号选取一位顾客，并为其服务。顾客和营业员的活动过程描述如下：

![](images/648ec47b8be2c80ef4f855d2ca5fdb0b1b907c47ab997e4736c5d6f705364fd0.jpg)  
题44-c图TLB的部分内容

![](images/4cf7fe2625c4c6e4a62dcb2dfbd7e547ed4b6613ce6d01d8f731fe99c38b16bc.jpg)

请添加必要的信号量和P、V（或waitO、signalO）操作，实现上述过程中的互斥与同步。要求写出完整的过程，说明信号量的含义并赋初值。

46．（7分）某文件系统为一级目录结构，文件的数据一次性写入磁盘，已写入的文件不可修改，但可多次创建新文件。请回答如下问题。

（1）在连续、链式、索引三种文件的数据块组织方式中，哪种更合适？要求说明理由。为定位文件数据块，需要FCB中设计哪些相关描述字段？

（2）为快速找到文件，对于FCB，是集中存储好，还是与对应的文件数据块连续存储好？要求说明理由。

47．（9分）某主机的MAC 地址为00-15-C5-C1-5E-28，IP 地址为10.2.128.100（私有地址)。题47-a 图是网络拓扑，题47-b 图是该主机进行Web 请求的1个以太网数据帧前80B 的十六进制及ASCII码内容。

![](images/799fe4722ec89c6773fffbfb88a823ef50ee93abd77752a3c2961e7534dbaad3.jpg)  
题47-a图网络拓扑

![](images/3face5936a8b26df7618b6b6be261c9de5bf132fae94477567c3c2ebbfd2f7aa.jpg)  
题47-b图以太网数据帧（前80B）

请参考图中的数据回答以下问题。

（1）Web 服务器的IP地址是什么？该主机的默认网关的MAC地址是什么？（2）该主机在构造题 $4 7 - 6$ 图的数据帧时，使用什么协议确定目的MAC地址？封装该协议请  
求报文的以太网帧的目的MAC地址是什么？（3）假设 HTTP/1.1 协议以持续的非流水线方式工作，一次请求-响应时间为 RTT，rfc.html  
页面引用了5个JPEG小图像,则从发出题47-b 图中的Web 请求开始到浏览器收到全部内容为止，  
需要多少个RTT?（4）该帧所封装的IP分组经过路由器R转发时，需修改IP分组头中的哪些字段?

# 注：以太网数据帧结构和IP分组头结构分别如题47-c图、题47-d图所示。

<table><tr><td>6B</td><td>6B</td><td>2B</td><td>46-1500B</td><td>4B</td></tr><tr><td>目的MAC地址</td><td>源MAC地址</td><td>类型</td><td>数据</td><td>CRC</td></tr></table>

<table><tr><td colspan="4">特0</td><td colspan="2">16 24 31</td></tr><tr><td>版本</td><td>头部 长度</td><td>服务类型</td><td colspan="2">总长度</td></tr><tr><td></td><td colspan="2">标识</td><td>标志</td><td>片偏移</td></tr><tr><td>生存时间(TTL)</td><td></td><td>协议</td><td></td><td>头部校验和</td></tr><tr><td colspan="5">源IP地址</td></tr><tr><td colspan="5">目的IP地址</td></tr></table>