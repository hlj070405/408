# 2016年全国硕士研究生人学统一考试计算机科学与技术学科联考计算机学科专业基础综合试题

一、单项选择题（第 $1 { \sim } 4 0$ 小题，每小题2分，共80分。下列每题给出的四个选项中，只有一个选项最符合试题要求）

1.已知表头元素为c的单链表在内存中的存储状态如下表所示。

<table><tr><td rowspan=2 colspan=5>地址         元素           链接地址</td></tr><tr><td rowspan=1 colspan=1></td></tr><tr><td rowspan=3 colspan=3>1000H1004H1008H</td><td rowspan=1 colspan=1>a</td><td rowspan=1 colspan=1>1010H</td></tr><tr><td rowspan=1 colspan=1>b</td><td rowspan=1 colspan=1>100CH</td></tr><tr><td rowspan=1 colspan=1>C</td><td rowspan=1 colspan=1>1000H</td></tr><tr><td rowspan=2 colspan=3>100CH1010H</td><td rowspan=1 colspan=1>d</td><td rowspan=1 colspan=1>NULL</td></tr><tr><td rowspan=1 colspan=2></td><td rowspan=1 colspan=1>e</td><td rowspan=1 colspan=1>1004H</td></tr><tr><td rowspan=1 colspan=3>1014H</td><td rowspan=1 colspan=1></td><td rowspan=1 colspan=1></td></tr></table>

现将f存放于1014H处并插入到单链表中，若f在逻辑上位于a和e之间，则a,e,f的“链接地址”依次是 。

A.1010H,1014H,1004H B.1010H,1004H,1014H C.1014H,1010H,1004H D.1014H,1004H,1010H

2.已知一个带有表头结点的双向循环链表L，结点结构为prevdatanext，其中，prev和next分别是指向其直接前驱和直接后继结点的指针。现要删除指针p所指的结点，正确的语句序列是 。

A.p->next->prev $=$ p->prev;p->prev->next $=$ p->prev;free(p);   
B.p->next->prev $=$ p->next;p->prev->next $=$ p->next; free(p);   
C.p->next->prev $=$ p->next;p->prev->next $=$ p->prev; free(p);   
D.p->next->prev $=$ p->prev;p->prev->next $=$ p->next; free(p);

3.设有下图所示的火车车轨，入口到出口之间有 $n$ 条轨道，列车的行进方向均为从左至右，列车可驶入任意一条轨道。现有编号为 $1 { \sim } 9$ 的9列列车，驶入的次序依次是8,4，2,5,3,9，1,6,7。若期望驶出的次序依次为 $1 { \sim } 9$ ，则 $n$ 至少是 。

![](images/eb71de8ccc8b26fb7bd09699c60561b350caf115aa88063bf0cce73d6fb381b2.jpg)

A.2 B.3 C.4 D.5

4.有一个100阶的三对角矩阵M，其元素 $m _ { i , j }$ $1 \leqslant i \leqslant 1 0 0$ , $1 \leqslant j \leqslant 1 0 0$ ）按行优先依次压缩存入下标从0开始的一维数组 $N$ 中。元素 $m _ { 3 0 , 3 0 }$ 在 $N$ 中的下标是 。

A.86 B.87 C.88 D.8

5．若森林F有15条边、25个结点，则F包含树的个数是 。

A.8 B.9 C.10 D.11

6．下列选项中，不是下图深度优先搜索序列的是 。

![](images/5c92452ccf07ed53ea050e27c83617d2b470d34e835177f4352161d34c93f685.jpg)

A. $\mathrm { V } _ { 1 } , \mathrm { V } _ { 5 } , \mathrm { V } _ { 4 } , \mathrm { V } _ { 3 } , \mathrm { V } _ { 2 }$ B. $\mathrm { V } _ { 1 } , \mathrm { V } _ { 3 } , \mathrm { V } _ { 2 } , \mathrm { V } _ { 5 } , \mathrm { V } _ { 4 }$   
C. $\mathrm { V } _ { 1 } , \mathrm { V } _ { 2 } , \mathrm { V } _ { 5 } , \mathrm { V } _ { 4 } , \mathrm { V } _ { 3 }$ D. $\mathrm { V } _ { 1 } , \mathrm { V } _ { 2 } , \mathrm { V } _ { 3 } , \mathrm { V } _ { 4 } , \mathrm { V } _ { 5 }$

7.若将n个顶点e条弧的有向图采用邻接表存储，则拓扑排序算法的时间复杂度是

A. ${ \mathrm { O } } ( n )$ B. ${ \mathrm { O } } ( n + e )$ C. ${ \mathrm { O } } ( n ^ { 2 } )$ D. O(ne)

8．使用迪杰斯特拉（Dijkstra）算法求下图中从顶点1到其他各顶点的最短路径，依次得到的各最短路径的目标顶点是 。

![](images/0d12bfcb9d30d2598674749eb743d86570702be94c43aa042e4408d73f09dbb7.jpg)

A. 5,2,3,4,6 B. 5,2,3,6,4   
C. 5,2,4,3,6 D. 5,2,6,3,4

9．在有n（n>1000）个元素的升序数组A中查找关键字x。查找算法的伪代码如下所示。

$k { = } 0$ ；   
while( $\mathtt { k } < \mathtt { n }$ 且 $\mathbb { A } \left[ \mathbf { k } \right] < \mathbf { x }$ ） $k { = } k { + } 3$ ；   
if $\mathtt { k } { < } \mathtt { n }$ 且 $\mathbb { A } \left[ \mathbf { k } \right] = = \mathbf { x }$ ）查找成功；   
else if $x - 1 < n$ 且 $\mathbb { A } \left[ \mathbb { k } { - } 1 \right] = = \mathbb { x } .$ ）查找成功； else if(k-2<n 且 A[k-2]==x)查找成功; else 查找失败;

本算法与折半查找算法相比，有可能具有更少比较次数的情形是 。

A.当 $\mathbf { x }$ 不在数组中 B.当 $\mathbf { x }$ 接近数组开头处C.当 $\mathbf { x }$ 接近数组结尾处 D.当 $\mathbf { x }$ 位于数组中间位置

10. $\mathbf { B } +$ 树不同于B树的特点之一是 。

A．能支持顺序查找 B．结点中含有关键字C．根结点至少有两个分支 D．所有叶结点都在同一层上

11．对10TB的数据文件进行排序，应使用的方法是 。

A．希尔排序 B．堆排序 C．快速排序 D．归并排

12．将高级语言源程序转换为机器级目标代码文件的程序是 。

A．汇编程序 B．链接程序 C．编译程序 D．解释程序

13．有如下C语言程序段short si $=$ -32767;

unsigned short usi = si;

执行上述两条语句后，usi的值为 。

A． -32767 B. 32767 C. 32768 D. 32769

14．某计算机字长为32位，按字节编址，采用小端（Little Endian）方式存放数据。假定有一个double 型变量，其机器数表示为1122 3344 5566 7788H，存放在0000 8040H开始的连续存储单元中，则存储单元 $0 0 0 0 ~ 8 0 4 6 \mathrm { H }$ 中存放的是 。

A.22H B.33H C. 77H D.66H

15．有如下C语言程序段：

for $\mathtt { k } { = } 0$ ； $\mathtt { k } { < } 1 0 0 0$ ； $k + + )$ $a [ { \bf k } ] = a [ { \bf k } ] + 3 2 ;$

若数组a及变量 $\mathbf { k }$ 均为int型，int型数据占4B，数据Cache采用直接映射方式，数据区大小为1KB、块大小为16B，该程序段执行前Cache为空，则该程序段执行过程中访问数组a的Cache缺失率约为

A. $1 . 2 5 \%$ B. $2 . 5 \%$ C. $1 2 . 5 \%$ D. $2 5 \%$

16．某存储器容量为64KB，按字节编址，地址 $4 0 0 0 \mathrm { H } { \sim } 5 \mathrm { F F F H }$ 位ROM区，其余为RAM区。若采用 $8 \mathbf { K } { \times } 4$ 位的SRAM芯片进行设计，则需要该芯片的数量是 。

A.7 B.8 C. 14 D.16

17．某指令格式如下所示。

<table><tr><td>OP</td><td>M</td><td>I</td><td>D</td></tr></table>

其中 M为寻址方式，I为变址寄存器编号，D为形式地址。若采用先变址后间址的寻址方式，则操作数的有效地址是 。

A. $\mathbf { I } + \mathbf { D }$ B. $\mathrm { ( I ) + D }$ C. $\left( \left( \mathrm { I } \right) + \mathrm { D } \right)$ D. $( ( \mathrm { I } ) ) + \mathrm { D }$

18．某计算机主存空间为4GB，字长为32位，按字节编址，采用32位字长指令字格式。若指令按字边界对齐存放，则程序计数器（PC）和指令寄存器（IR）的位数至少分别是 。

A.30、30 B.30、32 C.32、30 D．32、32

19．在无转发机制的五段基本流水线（取指、译码/读寄存器、运算、访写回寄存器）中，下列指令序列存在数据冒险的指令对是 。

I1: add R1,R2,R3; $( \mathtt { R 2 } ) + ( \mathtt { R 3 } ) \mathtt { \to } \mathtt { R 1 }$   
I2: add R5,R2,R4; $( \mathtt { R 2 } ) + ( \mathtt { R 4 } ) {  } \mathtt { R 5 }$   
I3: add R4, R5,R3； $( \mathbb { R } 5 ) + ( \mathbb { R } 3 ) {  } \mathbb { R } 4$   
I4: add R5,R2,R6; $( \mathtt { R 2 } ) + ( \mathtt { R 6 } ) {  } \mathtt { R 5 }$

A．I1 和I2 B．I2 和I3 C.I2和I4 D.I3 和I4

20．单周期处理器中所有指令的指令周期为一个时钟周期。下列关于单周期处理器的叙述中，错误的是 。

A．可以采用单总线结构数据通路 B．处理器时钟频率较低C．在指令执行过程中控制信号不变 D．每条指令的CPI为1

21．下列关于总线设计的叙述中，错误的是 。

A．并行总线传输比串行总线传输速度快B．采用信号线复用技术可减少信号线数量C．采用突发传输方式可提高总线数据传输率D．采用分离事务通信方式可提高总线利用率

22．异常是指令执行过程中在处理器内部发生的特殊事件，中断是来自处理器外部的请求事件。下列关于中断或异常情况的叙述中，错误的是 。

A．“访存时缺页”属于中断 B．“整数除以 $0 ^ { \dprime }$ 属于异常 C．“DMA传送结束”属于中断 D．“存储保护错”属于异常

23．下列关于批处理系统的叙述中，正确的是

I．批处理系统允许多个用户与计算机直接交互ⅡI．批处理系统分为单道批处理系统和多道批处理系统III．中断技术使得多道批处理系统和I/O 设备可与CPU并行工作

A．仅II、III B.仅I C.仅I、I D．仅I、III

24．某单CPU系统中有输入和输出设备各1台，现有3个并发执行的作业，每个作业的输入、计算和输出时间均分别为 2ms、3ms 和 $4 \mathrm { m } \mathbf { s }$ ，且都按输入、计算和输出的顺序执行，则执行完3个作业需要的时间最少是 。

A. $1 5 \mathrm { m s }$ B. $1 7 \mathrm { m s }$ C. $2 2 \mathrm { m } \mathrm { s }$ D. 27ms

25．系统中有3个不同的临界资源 $\mathbf { R } _ { 1 } , \mathbf { R } _ { 2 }$ 和 ${ \bf R } _ { 3 }$ ，被4个进程 ${ \mathtt { p } } _ { 1 } , { \mathtt { p } } _ { 2 } , { \mathtt { p } } _ { 3 }$ 及 ${ \mathfrak { p } } _ { 4 }$ 共享。各进程对资源的需求为： ${ \mathfrak { p } } _ { 1 }$ 申请 ${ \bf R } _ { 1 }$ 和 ${ \bf R } _ { 2 }$ ， ${ \mathfrak { p } } _ { 2 }$ 申请 ${ \tt R } _ { 2 }$ 和 ${ \bf R } _ { 3 }$ ， ${ \mathfrak { p } } _ { 3 }$ 申请 ${ \bf R } _ { 1 }$ 和 ${ \bf R } _ { 3 }$ ， ${ \mathfrak { p } } _ { 4 }$ 申请 ${ \bf R } _ { 2 }$ 。若系统出现死锁，则处于死锁状态的进程数至少是

A.1 B.2 C.3 D.4

26．某系统采用改进型CLOCK置换算法，页表项中字段A为访问位， $\mathbf { M }$ 为修改位。 $\mathbf A = 0$ 表示页最近没有被访问， $\mathbf A = 1$ 表示页最近被访问过。 $\mathbf M = 0$ 表示页没有被修改过， $\mathbf M = 1$ 表示页被修改过。按(A,M)所有可能的取值，将页分为四类： $( 0 , 0 ) , ( 1 , 0 ) , ( 0 , 1 ) \sharp \mathtt { I } ( 1 , 1 ) ;$ ，则该算法淘汰页的次序为

A. $( 0 , 0 ) , ( 0 , 1 ) , ( 1 , 0 ) , ( 1 , 1 )$ B. $( 0 , 0 ) , ( 1 , 0 ) , ( 0 , 1 ) , ( 1 , 1 )$ C. (0, 0), (0,1), (1, 1), (1, 0) D. $( 0 , 0 ) , ( 1 , 1 ) , ( 0 , 1 ) , ( 1 , 0 )$

27．使用 TSL（Test and SetLock）指令实现进程互斥的伪代码如下所示。

do{ while(TSL(&lock)）; critical section; lock $\equiv$ FALSE;   
}while(TRUE);

下列与该实现机制相关的叙述中，正确的是 。

A．退出临界区的进程负责唤醒阻塞态进程 B．等待进入临界区的进程不会主动放弃CPU C．上述伪代码满足“让权等待”的同步准则 D．while(TSL(&lock))语句应在关中断状态下执行

28．某进程的段表内容如下所示。

<table><tr><td rowspan=4 colspan=1>段号012</td><td rowspan=1 colspan=1>段长</td><td rowspan=1 colspan=1>内存起始地址</td><td rowspan=1 colspan=1>权限</td><td rowspan=1 colspan=1>状态</td></tr><tr><td rowspan=1 colspan=1>100</td><td rowspan=1 colspan=1>6000</td><td rowspan=1 colspan=1>只读</td><td rowspan=1 colspan=1>在内存</td></tr><tr><td rowspan=1 colspan=1>200</td><td rowspan=1 colspan=1>：</td><td rowspan=1 colspan=1>读写</td><td rowspan=1 colspan=1>不在内存</td></tr><tr><td rowspan=1 colspan=1>300</td><td rowspan=1 colspan=1>4000</td><td rowspan=1 colspan=1>读写</td><td rowspan=1 colspan=1>在内存</td></tr></table>

当访问段号为2、段内地址为400 的逻辑地址时，进行地址转换的结果是 。

A．段缺失异常 B．得到内存地址4400 C．越权异常 D．越界异常

29．某进程访问页面的序列如下所示。

…,1,3,4,5,6,0,3,2,3,2,▲0,4,0,3,2,9,2,1,t 时间若工作集的窗口大小为6，则在 $t$ 时刻的工作集为 。

A.{6,0,3,2} B.{2,3,0,4} C.{0,4,3,2,9} D. {4,5,6,0,3,2}

30．进程 ${ \bf P } _ { 1 }$ 和 ${ \bf P } _ { 2 }$ 均包含并发执行的线程，部分伪代码描述如下所示。

<table><tr><td>//进程P int x= 0; Thread1() li int a; a=1; x += 1; 一</td><td>//进程P2 int x = 0; Thread3( ) { int a; a=x; x += 3;</td></tr></table>

下列选项中，需要互斥执行的操作是 。

A. $\mathsf { a } = 1$ 与 $\mathtt { a } = 2$ B. ${ \mathfrak { a } } = \mathbf { x }$ 与 $\boldsymbol { \mathsf { b } } = \boldsymbol { \mathsf { x } }$ C. $\mathbf { x } + = 1$ 与 $\mathbf { x } + = 2$ D. $\mathbf { x } + = 1$ 与 $\mathbf { x } + = 3$

31．下列关于 SPOOLing 技术的叙述中，错误的是 。

A．需要外存的支持  
B．需要多道程序设计技术的支持  
C．可以让多个作业共享一台独占设备  
D．由用户作业控制设备与输入/输出井之间的数据传送

32．下列关于管程的叙述中，错误的是 。

A．管程只能用于实现进程的互斥B．管程是由编程语言支持的进程同步机制C．任何时候只能有一个进程在管程中执行D．管程中定义的变量只能被管程内的过程访问

# 题 ${ \underline { { 3 3 } } } { \sim } 4 1$ 均依据题 $3 3 \sim 4 1$ 图回答。

33．在OSI参考模型中，R1、Switch、Hub 实现的最高功能层分别是 a

A.2、2、1 B.2、2、2  
C.3、2、1 D.3、2、2

34．若连接R2和R3链路的频率带宽为 ${ \bf 8 k H z }$ ，信噪比为30dB，该链路实际数据传输速率约为理论最大数据传输速率的 $5 0 \%$ ，则该链路的实际数据传输速率约是 。

A.8kbps B．20kbps C. 40kbps D．80kbps

![](images/9451a0e514a79b2ba4b6b20520c07467f4eb8e88bdd9c46e469ec642d1bd2cf8.jpg)  
题 $3 3 { \sim } 4 1$ 图

35．若主机H2向主机H4 发送1个数据帧，主机H4向主机H2立即发送一个确认帧，则除 H4外，从物理层上能够收到该确认帧的主机还有 。

A.仅H2 B．仅H3  
C．仅H1、H2 D．仅H2、H3

36．若Hub 再生比特流过程中，会产生 $1 . 5 3 5 \mu \mathrm { s }$ 延时，信号传播速度为 $2 0 0 \mathrm { m } / \mu \mathrm { s }$ ，不考虑以太网帧的前导码，则H3与H4之间理论上可以相距的最远距离是 。

A. ${ 2 0 0 } \mathrm { m }$ B. $2 0 5 \mathrm { m }$   
C. $3 5 9 \mathrm { m }$ D. ${ 5 1 2 } \mathrm { m }$

37.假设R1、R2、R3采用RIP协议交换路由信息，且均已收敛。若R3检测到网络201.1.2.0/25不可达，并向R2通告一次新的距离向量，则R2更新后，其到达该网络的距离是 。

A.2 B.3  
C.16 D.17

38．假设连接R1、R2和R3之间的点对点链路使用 $2 0 1 . 1 . 3 . \mathbf { x } / 3 0$ 地址，当H3 访问 Web 服务器 S 时，R2 转发出去的封装 HTTP 请求报文的 IP 分组的源 IP 地址和目的 IP 地址分别是

A． 192.168.3.251,130.18.10.1 B. 192.168.3.251,201.1.3.9   
C. 201.1.3.8,130.18.10.1 D. 201.1.3.10,130.18.10.1

39．若H1与H2的默认网关和子网掩码均分别配置为192.168.3.1和255.255.255.128，H3和 H4 的默认网关和子网掩码均分别配置为192.168.3.254和 255.255.255.128，则下列现象中可能发生的是 。

A．H1不能与H2进行正常 IP 通信 B．H2与H4均不能访问 InternetC．H1不能与H3 进行正常IP通信 D．H3不能与H4 进行正常IP通信

40．假设所有域名服务器均采用迭代查询方式进行域名解析。当H4 访问规范域名为www.abc.xyz.com 的网站时，域名服务器 201.1.1.1在完成该域名解析过程中，可能发出DNS 查询的最少和最多次数分别是

A.0,3 B. 1,3 C.0,4 D. 1,4.

# 二、综合应用题（第 $4 1 { \sim } 4 7$ 小题，共70分）

41．假设题 $3 3 { \sim } 4 1$ 图中的H3访问Web 服务器S时，S为新建的TCP连接分配了20KB（ ${ \bf K } = 1 0 2 4 { \bf \rho }$ ）的接收缓存，最大段长 $\mathbf { M S S } = 1 \mathbf { K B }$ ，平均往返时间 $\mathrm { R T T } . = 2 0 0 \mathrm { m s }$ 。H3 建立连接时的初始序号为100，且持续以MSS 大小的段向 S发送数据，拥塞窗口初始阈值为32KB；S 对收到的每个段进行确认，并通告新的接收窗口。假定TCP连接建立完成后，S端的TCP接收缓存仅有数据存入而无数据取出。请回答下列问题。

（1）在TCP 连接建立过程中，H3收到的 S发送过来的第二次握手TCP段的 SYN和 ACK标志位的值分别是多少？确认序号是多少？

（2)H3收到的第8个确认段所通告的接收窗口是多少？此时H3的拥塞窗口变为多少？H3的发送窗口变为多少？

（3）当H3的发送窗口等于0时，下一个待发送的数据段序号是多少？H3从发送第1个数据段到发送窗口等于0时刻为止，平均数据传输速率是多少（忽略段的传输延时）？

（4）若H3与S之间通信已经结束，在 $t$ 时刻H3请求断开该连接，则从 $t$ 时刻起，S释放该连接的最短时间是多少？

42．如果一棵非空 $k$ $( k { \geqslant } 2 )$ 叉树 $\mathrm { T }$ 中每个非叶结点都有 $k$ 个孩子，则称T为正则 $k$ 叉树。请回答下列问题并给出推导过程。

（1）若T有 $^ { m }$ 个非叶结点，则 $\mathrm { T }$ 中的叶结点有多少个？

（2）若T的高度为 $h$ （单结点的树 $h = 1 ,$ ，则 $\mathrm { T }$ 的结点数最多为多少个？最少为多少个？

43．已知由 $_ n$ （ $n { \geqslant } 2 )$ ，个正整数构成的集合 $A = \{ a _ { k } | 0 { \leqslant } k < n \}$ ，将其划分为两个不相交的子集 $A _ { 1 }$ 和 $A _ { 2 }$ ，元素个数分别是 $n _ { 1 }$ 和 $n _ { 2 } , \ { \cal A } _ { 1 }$ 和 $\ b { A _ { 2 } }$ 中元素之和分别为 $S _ { 1 }$ 和 $S _ { 2 }$ 。设计一个尽可能高效的划分算法，满足 $\left| n _ { 1 } - n _ { 2 } \right|$ 最小且 $\vert S _ { 1 } { - } S _ { 2 } \vert$ 最大。要求：

（1）给出算法的基本设计思想。

（2）根据设计思想，采用C或 $\mathbf { C } { + + }$ 语言描述算法，关键之处给出注释。

（3）说明你所设计算法的平均时间复杂度和空间复杂度。

44．假定CPU主频为 ${ \sf S 0 M H z }$ ，CPI为4。设备D采用异步串行通信方式向主机传送7位ASCII字符，通信规程中有1位奇校验位和1位停止位，从D接收启动命令到字符送入I/O 端口需要 $0 . 5 \mathrm { m s }$ 。请回答下列问题，要求说明理由。

（1）每传送一个字符，在异步串行通信线上共需传输多少位？在设备D持续工作过程中，每秒钟最多可向I/O端口送入多少个字符？

（2）设备D采用中断方式进行输入/输出，示意图如下。

工作 完成 工作 工作 完成  
外设D [1 1 1  
CPU 1 启动 应 响应

I/O 端口每收到一个字符申请一次中断，中断响应需10个时钟周期，中断服务程序共有 20条指令，其中第15条指令启动D工作。若CPU需从D读取1000个字符，则完成这一任务所需时间大约是多少个时钟周期？CPU用于完成这一任务的时间大约是多少个时钟周期？在中断响应阶段CPU进行了哪些操作？

45．某计算机采用页式虚拟存储管理方式，按字节编址，虚拟地址为32位，物理地址为  
24位，页大小为8KB；TLB采用全相联映射；Cache数据区大小为64KB，按2路组相联方式

组织，主存块大小为64B。存储访问过程的示意图如下。

![](images/31de6741d4cc5b1047626b9d82b4cfb9c46a194f2ae611a278b811cd263d0d0e.jpg)

请回答下列问题。

（1）图中字段 $\mathbf { A } { \sim } \mathbf { G }$ 的位数各是多少？TLB标记字段B中存放的是什么信息？

（2）将块号为4099 的主存块装入到Cache中时，所映射的Cache 组号是多少？对应的H字段内容是什么？

（3）Cache缺失处理的时间开销大还是缺页处理的时间开销大？为什么？

（4）为什么Cache可以采用直写（Write Through）策略，而修改页面内容时总是采用回写Write Back）策略。

46．某进程调度程序采用基于优先数（priority）的调度策略，即选择优先数最小的进程运行，进程创建时由用户指定一个nice作为静态优先数。为了动态调整优先数，引入运行时间cpuTime和等待时间waitTime，初值均为0。进程处于执行态时，cpuTime 定时加1，且waitTime置0；进程处于就绪态时，cpuTime置0，waitTime 定时加1。请回答下列问题。

（1）若调度程序只将 nice 的值作为进程的优先数，即 priority $=$ nice，则可能会出现饥饿现象，为什么？

（2）使用nice、cpuTime和waitTime 设计一种动态优先数计算方法，以避免产生饥饿现象，并说明waitTime 的作用。

47．某磁盘文件系统使用链接分配方式组织文件，簇大小为4KB。目录文件的每个目录项包括文件名和文件的第一个簇号，其他簇号存放在文件分配表FAT中。

（1）假定目录树如下图所示，各文件占用的簇号及顺序如下表所示，其中dir、dir1是目录，filel、file2是用户文件。请给出所有目录文件的内容。

dir dir1 filel 自le2

<table><tr><td rowspan=1 colspan=1>文件名</td><td rowspan=1 colspan=1>簇号</td></tr><tr><td rowspan=1 colspan=1>dir</td><td rowspan=1 colspan=1>1</td></tr><tr><td rowspan=1 colspan=1>dir1</td><td rowspan=1 colspan=1>48</td></tr><tr><td rowspan=1 colspan=1>file1</td><td rowspan=1 colspan=1>100、106、108</td></tr><tr><td rowspan=1 colspan=1>file2</td><td rowspan=1 colspan=1>200、201、202</td></tr></table>

（2）若FAT的每个表项仅存放簇号，占2字节，则FAT的最大长度为多少字节？该文件系统支持的文件长度最大是多少？

（3）系统通过目录文件和FAT实现对文件的按名存取，说明 file1的106、108两个簇号分别存放在FAT 的哪个表项中。

（4）假设仅FAT和dir 目录文件已读入内存，若需将文件dir/dir1/ file的第 5000 个字节读入内存，则要访问哪几个簇？