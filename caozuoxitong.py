"""操作系统期末复习测验（Streamlit 应用）。

题库依据课程课件（第 1～8 章）与《期末复习范围.docx》（含第 9 章 DOS 命令）整理：
- 单项选择题 20 题 × 2 分 = 40 分
- 多项选择题 10 题 × 2 分 = 20 分
- 判断题 10 题 × 1 分 = 10 分
- 填空题 10 题 × 1 分 = 10 分
- 简答题 5 题 × 4 分 = 20 分（含 1 道 RR 调度综合题）

满分 100 分；其中客观题 80 分自动批改，简答题 20 分附参考答案供自评。
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

import streamlit as st

st.set_page_config(
    page_title="操作系统期末复习测验",
    page_icon=":material/school:",
)

MODE_OPTIONS = ["练习模式", "考试模式"]

# ---------------------------------------------------------------------------
# 题库
# ---------------------------------------------------------------------------

SINGLE_CHOICE: list[dict[str, Any]] = [
    {
        "id": "S01",
        "chapter": "第1章 · 操作系统的目标",
        "question": "操作系统的主要目标包括方便性、有效性、可扩充性和（    ）。",
        "options": ["开放性", "实时性", "多路性", "交互性"],
        "answer": "A",
        "explanation": "操作系统的目标包括方便性、有效性、可扩充性和开放性。实时性、多路性、交互性等是分时系统或实时系统的特征，不属于操作系统的四个目标。",
    },
    {
        "id": "S02",
        "chapter": "第1章 · 操作系统的基本特征",
        "question": "两个或多个事件在同一时间间隔内发生，这种特征称为（    ）。",
        "options": ["并行性", "并发性", "共享性", "异步性"],
        "answer": "B",
        "explanation": "并行性强调两个或多个事件在同一时刻发生；并发性强调它们在同一时间间隔内发生。操作系统的基本特征是并发、共享、虚拟和异步。",
    },
    {
        "id": "S03",
        "chapter": "第1章 · 分时系统",
        "question": "下列各项中，不属于分时系统特征的是（    ）。",
        "options": ["多路性", "独立性", "及时性", "封闭性"],
        "answer": "D",
        "explanation": "分时系统具有多路性、独立性、及时性和交互性四个特征。封闭性是程序顺序执行时的特征，不是分时系统的特征。",
    },
    {
        "id": "S04",
        "chapter": "第1章 · 多道批处理系统",
        "question": "多道批处理系统的主要缺点是（    ）。",
        "options": [
            "资源利用率低",
            "系统吞吐量小",
            "平均周转时间长、无交互能力",
            "不能实现并发执行",
        ],
        "answer": "C",
        "explanation": "多道批处理系统的优点是资源利用率高、系统吞吐量大；主要缺点是平均周转时间长、无交互能力。它通过多道程序并发执行来提高资源利用率和系统吞吐量。",
    },
    {
        "id": "S05",
        "chapter": "第2章 · 前趋图",
        "question": "用于描述进程之间执行先后顺序的有向无循环图称为（    ）。",
        "options": ["进程图", "前趋图", "状态转换图", "资源分配图"],
        "answer": "B",
        "explanation": "前趋图是一个有向无循环图（DAG），用于描述进程之间执行的先后顺序，结点可表示进程、程序段或语句，有向边表示前趋关系；前趋图中不允许出现循环。进程图描述的是进程家族关系。",
    },
    {
        "id": "S06",
        "chapter": "第2章 · 进程的基本状态及转换",
        "question": "正在执行的进程因分配给它的时间片用完而被暂停执行，其状态应转换为（    ）。",
        "options": ["就绪", "阻塞", "终止", "创建"],
        "answer": "A",
        "explanation": "执行 → 就绪：时间片用完或被更高优先级进程抢占；执行 → 阻塞：等待某事件（如 I/O）发生；阻塞 → 就绪：所等待的事件发生；就绪 → 执行：被调度并获得处理机。",
    },
    {
        "id": "S07",
        "chapter": "第7章 · 文件类型",
        "question": "按文件性质和用途分类，由标准子例程及常用例程构成、允许用户调用但不允许修改的文件是（    ）。",
        "options": ["系统文件", "用户文件", "库文件", "目录文件"],
        "answer": "C",
        "explanation": "按性质和用途，文件分为系统文件、用户文件和库文件。库文件由标准子例程及常用例程构成，允许用户调用，但不允许修改。",
    },
    {
        "id": "S08",
        "chapter": "第2章 · 进程控制块（PCB）",
        "question": "下列各项中，不属于进程控制块（PCB）作用的是（    ）。",
        "options": [
            "作为进程独立运行基本单位的标志",
            "提供进程管理所需的信息",
            "提供进程调度所需的信息",
            "存放进程的全部用户程序和数据",
        ],
        "answer": "D",
        "explanation": "PCB 是进程存在的唯一标志，作用是：作为独立运行基本单位的标志、实现间断性运行方式、提供进程管理与调度所需的信息、实现与其他进程的同步与通信。程序和数据分别放在程序段和数据段中，不是 PCB 的内容。",
    },
    {
        "id": "S09",
        "chapter": "第2章 · 进程的创建",
        "question": "进程创建过程中，操作系统首先应完成的工作是（    ）。",
        "options": [
            "初始化进程控制块",
            "申请空白 PCB 并获得唯一数字标识符",
            "为新进程分配内存和 I/O 等资源",
            "将新进程插入就绪队列",
        ],
        "answer": "B",
        "explanation": "进程创建的步骤依次为：① 申请空白 PCB，并获得唯一的数字标识符；② 为新进程分配运行所需的资源；③ 初始化 PCB；④ 若就绪队列能够接纳新进程，则将其插入就绪队列。因此第一步是 B。",
    },
    {
        "id": "S10",
        "chapter": "第9章 · DOS 常用命令",
        "question": "在 DOS 中，RD 命令的功能是（    ）。",
        "options": [
            "建立下一级子目录",
            "删除指定盘、指定目录下的空子目录",
            "显示磁盘上的树状目录",
            "显示指定文件的内容",
        ],
        "answer": "B",
        "explanation": "MD 建立下一级子目录；RD 删除指定盘、指定目录下的空子目录，所删目录必须为空；tree 显示磁盘上的树状目录；type 显示指定文件的内容；dir 列出目录清单或文件信息；cd 改变或设置当前目录；COPY 复制文件。",
    },
    {
        "id": "S11",
        "chapter": "第3章 · 处理机调度的层次",
        "question": "引入中级调度（内存调度）的主要目的是（    ）。",
        "options": [
            "决定把外存上哪些作业调入内存",
            "决定就绪队列中哪个进程获得处理机",
            "提高内存利用率和系统吞吐量",
            "实现用户与计算机的交互",
        ],
        "answer": "C",
        "explanation": "高级调度（长程调度、作业调度）决定把外存后备队列中的哪些作业调入内存；低级调度（短程调度、进程调度）决定就绪队列中哪个进程获得处理机；中级调度（内存调度）通过挂起和激活（换出和换入）提高内存利用率和系统吞吐量。",
    },
    {
        "id": "S12",
        "chapter": "第3章 · 轮转调度算法（RR）",
        "question": "在时间片轮转（RR）调度算法中，若一个时间片用完而进程尚未运行完毕，调度程序应将该进程（    ）。",
        "options": [
            "撤销",
            "送回就绪队列末尾",
            "放入阻塞队列",
            "继续在当前处理机上执行",
        ],
        "answer": "B",
        "explanation": "RR 算法将就绪进程按 FCFS 策略排成就绪队列，队首进程每次运行一个时间片。若时间片用完而进程尚未完成，调度程序把它送回就绪队列末尾，再调度新的队首进程；若时间片未用完进程即已完成，则立即调度下一个进程。",
    },
    {
        "id": "S13",
        "chapter": "第3章 · 优先级调度算法",
        "question": "非抢占式优先级调度算法的特点是（    ）。",
        "options": [
            "只要出现更高优先级的进程就立即抢占当前进程",
            "一旦把处理机分配给就绪队列中优先级最高的进程，该进程就一直执行到完成或因事件放弃处理机",
            "每个进程每次只运行一个时间片",
            "按作业到达的先后次序分配处理机",
        ],
        "answer": "B",
        "explanation": "非抢占式优先级调度：把处理机分配给就绪队列中优先级最高的进程后，该进程一直执行到完成或主动放弃处理机（阻塞），期间不会被抢占。抢占式优先级调度则在出现更高优先级进程时立即抢占。C 描述的是轮转调度，D 描述的是先来先服务调度。",
    },
    {
        "id": "S14",
        "chapter": "第8章 · 连续组织方式",
        "question": "关于磁盘文件的连续组织方式，下列叙述正确的是（    ）。",
        "options": [
            "要求为文件分配连续的存储空间，且必须事先知道文件的长度",
            "文件可分散存放在多个不连续盘块中，并通过指针链接",
            "删除和插入记录非常灵活",
            "能自动适应文件的动态增长",
        ],
        "answer": "A",
        "explanation": "连续组织方式的主要缺点是：① 要求为一个文件分配连续的存储空间；② 必须事先知道文件的长度；③ 不能灵活地删除和插入记录；④ 对动态增长的文件很难分配空间。B、C、D 描述的是链接组织方式的优点。",
    },
    {
        "id": "S15",
        "chapter": "第4章 · 固定分区分配",
        "question": "固定分区分配的主要特点是（    ）。",
        "options": [
            "分区数量和大小在系统运行前已固定，每个分区装入一道作业",
            "根据作业大小动态划分分区",
            "一个作业可分散装入多个分区",
            "不会产生任何内部碎片",
        ],
        "answer": "A",
        "explanation": "固定分区分配在系统运行前把用户空间划分为若干固定大小的分区（分区大小可相等或不等），每个分区装入一道作业，并通过分区使用表管理。它会产生内部碎片；根据作业大小动态划分分区是动态分区分配。",
    },
    {
        "id": "S16",
        "chapter": "第4章 · 动态分区分配算法",
        "question": "最佳适应（Best Fit）算法在分配内存时，总是选择（    ）。",
        "options": [
            "地址最低的能满足要求的空闲分区",
            "最大的空闲分区",
            "能满足要求且最小的空闲分区",
            "从上次分配位置之后找到的第一个空闲分区",
        ],
        "answer": "C",
        "explanation": "首次适应（FF）从链首开始找第一个满足要求的空闲分区（按地址递增链接）；循环首次适应（NF）从上次找到的空闲分区的下一个开始查找；最佳适应（BF）选择能满足要求且最小的空闲分区（按容量从小到大排列，容易留下难以利用的小碎片）；最坏适应（WF）选择最大的空闲分区。D 描述的是 NF。",
    },
    {
        "id": "S17",
        "chapter": "第4章 · 分页地址变换",
        "question": "某分页系统页面大小为 1KB，逻辑地址为 2170（十进制），则页号 P 和页内地址 d 分别为（    ）。",
        "options": ["P=2，d=122", "P=2，d=146", "P=1，d=1146", "P=3，d=98"],
        "answer": "A",
        "explanation": "1KB = 1024B，页号 P = INT(2170 / 1024) = 2，页内地址 d = 2170 MOD 1024 = 2170 − 2048 = 122。",
    },
    {
        "id": "S18",
        "chapter": "第4章 · 页表",
        "question": "分页存储管理系统中，页表的主要作用是（    ）。",
        "options": [
            "实现从页号到物理块号的地址映射",
            "保存进程的全部程序和数据",
            "记录磁盘空闲分区的大小",
            "实现 I/O 设备的分配",
        ],
        "answer": "A",
        "explanation": "系统为每个进程建立一张页表，页表项记录页号对应的物理块号。页表的作用是实现从页号到物理块号的地址映射，再与页内地址拼接形成物理地址。",
    },
    {
        "id": "S19",
        "chapter": "第6章 · I/O 控制方式",
        "question": "关于直接存储器访问（DMA）方式，下列叙述正确的是（    ）。",
        "options": [
            "以字节为单位传送，每传送一个字节就中断一次 CPU",
            "数据在设备与内存之间直接传送，以数据块为单位，仅在传送开始和结束时需要 CPU 干预",
            "传送全程 CPU 必须不断查询设备状态",
            "仅适用于键盘等低速字符设备",
        ],
        "answer": "B",
        "explanation": "DMA 方式以数据块为基本传送单位，数据从设备直接送入内存（或相反），仅在一个或多个数据块的开始和结束时才需要 CPU 干预，整块数据的传送由 DMA 控制器控制。A 是中断驱动方式的特点，C 是轮询方式的特点；DMA 适用于高速块设备。",
    },
    {
        "id": "S20",
        "chapter": "第6章 · 磁盘调度算法",
        "question": "某磁盘磁头当前位于 100 号磁道，等待访问的磁道号依次为 55、58、39、18、90、160、150、38、184。若采用最短寻道时间优先（SSTF）算法，首先访问的磁道号是（    ）。",
        "options": ["55", "58", "90", "160"],
        "answer": "C",
        "explanation": "SSTF 每次选择距当前磁头所在磁道最近的请求。当前磁头在 100 号磁道：到 90 的距离为 10，到 58 为 42，到 55 为 45，到 160 为 60，故首先访问 90 号磁道；此后依次访问 58、55、39、38、18、150、160、184。SSTF 可能导致远距离请求“饥饿”。",
    },
]

MULTIPLE_CHOICE: list[dict[str, Any]] = [
    {
        "id": "M01",
        "chapter": "第1章 · 操作系统的基本特征",
        "question": "操作系统的基本特征包括（    ）。",
        "options": ["并发", "共享", "虚拟", "异步", "顺序性"],
        "answer": "ABCD",
        "explanation": "操作系统具有并发、共享、虚拟和异步四个基本特征。顺序性是程序顺序执行时的特征，不是操作系统的基本特征。",
    },
    {
        "id": "M02",
        "chapter": "第1章 · 操作系统的主要功能",
        "question": "操作系统的主要功能包括（    ）。",
        "options": [
            "处理机管理",
            "存储器管理",
            "设备管理",
            "文件管理",
            "用户接口",
            "编译用户源程序",
        ],
        "answer": "ABCDE",
        "explanation": "传统操作系统具有处理机管理、存储器管理、设备管理和文件管理等功能；为方便用户使用，还需提供用户接口（联机用户接口、脱机用户接口、图形用户接口以及程序接口）。编译用户源程序由编译程序完成，不属于操作系统的主要功能。",
    },
    {
        "id": "M03",
        "chapter": "第2章 · 进程的特征",
        "question": "进程的基本特征包括（    ）。",
        "options": ["动态性", "并发性", "独立性", "异步性", "静态永久性"],
        "answer": "ABCD",
        "explanation": "进程的基本特征有：动态性（动态创建与消亡）、并发性、独立性（系统进行资源分配和调度的独立单位）和异步性（“走走停停”地以不可预知的速度推进）。进程是动态概念，不是静态永久的。",
    },
    {
        "id": "M04",
        "chapter": "第9章 · DOS 常用命令",
        "question": "关于 DOS 常用命令，下列说法正确的有（    ）。",
        "options": [
            "`dir`：列出目录清单或文件信息",
            "`cd`：改变或设置当前目录",
            "`MD`：在指定目录下建立一个下一级子目录",
            "`RD`：删除非空子目录及其中的所有文件",
            "`tree`：显示磁盘上的树状目录",
        ],
        "answer": "ABCE",
        "explanation": "`dir` 列出目录清单或文件信息；`cd` 改变或设置当前目录；`MD` 建立下一级子目录；`tree` 显示树状目录；`type` 显示指定文件内容；`COPY` 复制文件。`RD` 只能删除空子目录，所删目录必须为空，不能删除非空子目录。通配符 `*` 代表任意多个字符，`?` 代表任意单个字符。",
    },
    {
        "id": "M05",
        "chapter": "第7章 · 文件系统的功能",
        "question": "文件系统的主要功能包括（    ）。",
        "options": [
            "对文件存储空间的管理",
            "对文件目录的管理",
            "将文件的逻辑地址转换为物理地址的机制",
            "对文件读和写的管理",
            "对文件的共享与保护",
            "对进程进行调度",
        ],
        "answer": "ABCDE",
        "explanation": "文件系统的主要功能包括：① 对文件存储空间的管理；② 对文件目录的管理；③ 将文件的逻辑地址转换为物理地址的机制；④ 对文件读和写的管理；⑤ 对文件的共享与保护。对进程进行调度属于处理机管理功能。",
    },
    {
        "id": "M06",
        "chapter": "第3章 · 死锁的必要条件",
        "question": "产生死锁的四个必要条件是（    ）。",
        "options": [
            "互斥条件",
            "请求和保持条件",
            "不可抢占条件",
            "循环等待条件",
            "资源有序分配条件",
        ],
        "answer": "ABCD",
        "explanation": "产生死锁必须同时具备四个必要条件：互斥条件、请求和保持条件、不可抢占条件、循环等待条件；只要其中任意一个条件不成立，死锁就不会发生。资源有序分配是破坏“循环等待”条件的预防方法，不是死锁的必要条件。",
    },
    {
        "id": "M07",
        "chapter": "第4章 · 动态分区分配算法",
        "question": "在动态分区分配方式中，常用的分区分配算法有（    ）。",
        "options": [
            "首次适应算法",
            "循环首次适应算法",
            "最佳适应算法",
            "最坏适应算法",
            "时间片轮转算法",
        ],
        "answer": "ABCD",
        "explanation": "基于顺序搜索的动态分区分配算法有：首次适应（FF）、循环首次适应（NF）、最佳适应（BF）和最坏适应（WF）算法。时间片轮转（RR）是处理机调度算法，不是分区分配算法。",
    },
    {
        "id": "M08",
        "chapter": "第4章 · 分页与分段",
        "question": "关于分页与分段存储管理，下列说法正确的有（    ）。",
        "options": [
            "页是信息的物理单位，段是信息的逻辑单位",
            "页的大小固定，段的长度不固定",
            "分页的地址空间是一维的，分段的地址空间是二维的",
            "分页的主要目的是提高内存利用率，分段的主要目的是满足用户需求",
            "页和段的大小都由用户任意指定",
        ],
        "answer": "ABCD",
        "explanation": "分页出于系统管理需要，主要目的是减少内存外碎片、提高内存利用率；页的大小固定，地址空间是一维的。分段出于用户需求，便于编程、共享、保护和动态增长；段的长度不固定，地址空间是二维的。页的大小由系统决定，不是由用户任意指定。",
    },
    {
        "id": "M09",
        "chapter": "第6章 · I/O 控制方式",
        "question": "对 I/O 设备的控制方式主要包括（    ）。",
        "options": [
            "采用轮询的可编程 I/O 方式",
            "采用中断的可编程 I/O 方式",
            "直接存储器访问（DMA）方式",
            "I/O 通道方式",
            "人工搬运方式",
        ],
        "answer": "ABCD",
        "explanation": "对 I/O 设备的四种控制方式是：① 采用轮询的可编程 I/O 方式；② 采用中断的可编程 I/O 方式；③ 直接存储器访问（DMA）方式；④ I/O 通道方式。从轮询、中断到 DMA、通道，CPU 的干预程度逐渐降低，并行程度逐渐提高。",
    },
    {
        "id": "M10",
        "chapter": "第6章 · 缓冲区管理",
        "question": "引入缓冲区的原因有（    ）。",
        "options": [
            "缓和 CPU 与 I/O 设备间速度不匹配的矛盾",
            "减少对 CPU 的中断频率，放宽对 CPU 中断响应时间的限制",
            "解决数据粒度不匹配的问题",
            "提高 CPU 与 I/O 设备之间的并行性",
            "完全消除 I/O 设备的机械延迟",
        ],
        "answer": "ABCD",
        "explanation": "引入缓冲区的主要原因有：① 缓和 CPU 与 I/O 设备间速度不匹配的矛盾；② 减少对 CPU 的中断频率，放宽对 CPU 中断响应时间的限制；③ 解决数据粒度不匹配的问题；④ 提高 CPU 与 I/O 设备之间的并行性。缓冲区不能消除 I/O 设备的机械延迟。",
    },
]

TRUE_FALSE: list[dict[str, Any]] = [
    {
        "id": "T01",
        "chapter": "第1章 · 并发与并行",
        "question": "并行性是指两个或多个事件在同一时间间隔内发生，并发性是指它们在同一时刻发生。",
        "answer": False,
        "explanation": "说法把两个概念颠倒了：并行性指两个或多个事件在同一时刻发生；并发性指两个或多个事件在同一时间间隔内发生。",
    },
    {
        "id": "T02",
        "chapter": "第2章 · 进程与程序",
        "question": "进程是动态的，程序是静态的；同一程序可以对应多个进程。",
        "answer": True,
        "explanation": "进程是程序的一次执行过程，具有动态性，被调度执行后产生、执行完毕后消亡；程序是一组指令的静态集合。只要对应的数据集不同，同一程序可以对应多个进程。",
    },
    {
        "id": "T03",
        "chapter": "第8章 · 连续组织方式",
        "question": "连续组织方式下，文件可以分散存放在多个不连续的盘块中，因此能很好地适应文件的动态增长。",
        "answer": False,
        "explanation": "连续组织方式要求为文件分配一组相邻接的盘块，必须事先知道文件长度，不能灵活地删除和插入记录，难以适应文件的动态增长。分散存放在不连续盘块中并通过指针链接是链接组织方式的特点。",
    },
    {
        "id": "T04",
        "chapter": "第3章 · 轮转调度算法",
        "question": "在时间片轮转调度算法中，时间片设置得越大越好。",
        "answer": False,
        "explanation": "时间片过大，轮转调度会退化为先来先服务，响应时间变长，影响分时系统的交互性；时间片过小，进程切换过于频繁，系统开销增大。时间片应大小适中，通常略大于多数交互式进程所需的一次处理时间。",
    },
    {
        "id": "T05",
        "chapter": "第3章 · 死锁的必要条件",
        "question": "死锁的四个必要条件是互斥条件、请求和保持条件、不可抢占条件和循环等待条件。",
        "answer": True,
        "explanation": "产生死锁必须同时具备互斥、请求和保持、不可抢占、循环等待四个必要条件；破坏其中任意一个条件，死锁就不会发生。",
    },
    {
        "id": "T06",
        "chapter": "第4章 · 固定分区分配",
        "question": "固定分区分配中，分区的大小和数量在系统运行期间可以根据作业大小动态调整。",
        "answer": False,
        "explanation": "固定分区分配在系统运行前就把用户空间划分为若干固定大小的分区（分区大小可相等或不等），运行期间分区大小和数量不变；根据作业大小动态划分分区是动态分区分配。",
    },
    {
        "id": "T07",
        "chapter": "第4章 · 分页地址变换",
        "question": "在基本分页存储管理方式中，页表存放在内存且不使用快表时，每存取一个数据通常需要访问内存两次。",
        "answer": True,
        "explanation": "第一次访问内存是查页表，找到逻辑页对应的物理块号；第二次访问内存是根据“物理块号 + 页内地址”拼接出的物理地址存取数据。使用快表（TLB）且命中时，可以减少一次访问内存。",
    },
    {
        "id": "T08",
        "chapter": "第6章 · DMA 方式",
        "question": "DMA 方式以字节为单位传送数据，每传送一个字节都需要 CPU 干预一次。",
        "answer": False,
        "explanation": "DMA 以数据块为单位传送数据，数据在设备与内存之间直接传送，仅在一个或多个数据块的开始和结束时才需要 CPU 干预。以字节为单位、每传送一个字节中断一次是中断驱动 I/O 方式的特点。",
    },
    {
        "id": "T09",
        "chapter": "第6章 · 磁盘调度算法",
        "question": "最短寻道时间优先（SSTF）算法可能导致某些远距离请求长期得不到服务，即出现“饥饿”现象。",
        "answer": True,
        "explanation": "SSTF 每次选择距当前磁头最近的请求；如果不断有距离较近的新请求到达，距离较远的请求可能长期得不到服务而“饥饿”。扫描（SCAN）等算法可以避免饥饿现象。",
    },
    {
        "id": "T10",
        "chapter": "第7章 · 数据项、记录和文件",
        "question": "数据项是最低级的数据组织形式，记录是一组相关数据项的集合，文件是由创建者所定义的、具有文件名的一组相关元素的集合。",
        "answer": True,
        "explanation": "文件系统的数据组织分为数据项、记录和文件三级：数据项是最低级的数据组织形式（分基本数据项和组合数据项）；记录是一组相关数据项的集合，用于描述对象某方面的属性；文件是由创建者定义的、具有文件名的一组相关元素的集合。",
    },
]

FILL_BLANK: list[dict[str, Any]] = [
    {
        "id": "F01",
        "chapter": "第1章 · 操作系统的基本特征",
        "question": "操作系统具有并发、共享、虚拟和（    ）四个基本特征。",
        "answers": ["异步", "异步性"],
        "display_answer": "异步（异步性）",
        "explanation": "操作系统的四个基本特征是并发、共享、虚拟和异步。其中并发和共享是最基本的特征，二者互为存在条件。",
    },
    {
        "id": "F02",
        "chapter": "第1章 · 分时系统的特征",
        "question": "分时系统具有多路性、独立性、及时性和（    ）四个特征。",
        "answers": ["交互性", "交互"],
        "display_answer": "交互性",
        "explanation": "分时系统的四个特征是：多路性（宏观上多个用户同时使用）、独立性（每个用户一个终端，互不干扰）、及时性（响应时间通常小于 2～3 秒）和交互性。",
    },
    {
        "id": "F03",
        "chapter": "第2章 · 程序顺序执行的特征",
        "question": "程序顺序执行时具有顺序性、封闭性和（    ）三个特征。",
        "answers": ["可再现性"],
        "display_answer": "可再现性",
        "explanation": "程序顺序执行的特征是顺序性、封闭性和可再现性；程序并发执行的特征是间断性、失去封闭性和不可再现性。",
    },
    {
        "id": "F04",
        "chapter": "第2章 · 进程的基本状态",
        "question": "进程的三种基本状态是就绪、执行（运行）和（    ）。",
        "answers": ["阻塞", "阻塞状态", "等待", "等待状态"],
        "display_answer": "阻塞（等待）",
        "explanation": "进程的三种基本状态：就绪态（进程可运行，只等处理机）、执行态（已获得处理机正在运行）、阻塞态（也称等待态，因等待某事件暂时无法运行）。",
    },
    {
        "id": "F05",
        "chapter": "第2章 · PCB 的组织方式",
        "question": "进程控制块（PCB）的三种常用组织方式是线性方式、链接方式和（    ）方式。",
        "answers": ["索引", "索引方式"],
        "display_answer": "索引",
        "explanation": "PCB 的三种组织方式：线性方式（所有 PCB 组织在一张线性表中）、链接方式（把同状态 PCB 通过链接字链接成队列）、索引方式（按进程状态建立就绪索引表、阻塞索引表等）。",
    },
    {
        "id": "F06",
        "chapter": "第2章 · 同步机制应遵循的准则",
        "question": "同步机制应遵循空闲让进、忙则等待、有限等待和（    ）四个准则。",
        "answers": ["让权等待"],
        "display_answer": "让权等待",
        "explanation": "同步机制应遵循的四个准则：空闲让进、忙则等待、有限等待、让权等待。让权等待要求处于等待状态的进程放弃占用 CPU，使其他进程有机会获得处理机。",
    },
    {
        "id": "F07",
        "chapter": "第3章 · 死锁的必要条件",
        "question": "产生死锁的四个必要条件是互斥条件、请求和保持条件、（    ）条件和循环等待条件。",
        "answers": ["不可抢占", "不可抢占条件", "不可剥夺", "不可剥夺条件"],
        "display_answer": "不可抢占（不可剥夺）",
        "explanation": "产生死锁的四个必要条件：互斥条件、请求和保持条件、不可抢占条件、循环等待条件。预防死锁主要通过破坏后三个条件实现。",
    },
    {
        "id": "F08",
        "chapter": "第4章 · 分页地址结构",
        "question": "在分页系统中，设页面大小为 L，逻辑地址为 A，则页内地址 d =（    ）。",
        "answers": ["A MOD L", "A%L", "A mod L", "A对L取模", "A对L取余"],
        "display_answer": "A MOD L（即 A % L）",
        "explanation": "页号 P = INT(A / L)，页内地址 d = A MOD L。例如页面大小为 1KB、逻辑地址 A = 2170 时，P = 2，d = 122。",
    },
    {
        "id": "F09",
        "chapter": "第6章 · I/O 控制方式",
        "question": "对 I/O 设备的控制方式中，以数据块为单位在设备与内存之间直接传送数据、仅在传送开始和结束时需要 CPU 干预的是（    ）方式。",
        "answers": [
            "DMA",
            "DMA方式",
            "直接存储器访问",
            "直接存储器访问方式",
            "直接存储器存取",
            "直接存储器存取方式",
        ],
        "display_answer": "DMA（直接存储器访问）",
        "explanation": "四种 I/O 控制方式：轮询的可编程 I/O 方式、中断的可编程 I/O 方式、直接存储器访问（DMA）方式、I/O 通道方式。DMA 以数据块为单位，数据直接送入内存，仅开始和结束需要 CPU 干预。",
    },
    {
        "id": "F10",
        "chapter": "第9章 · DOS 常用命令",
        "question": "在 DOS 中，用于显示指定文件内容的命令是（    ）。",
        "answers": ["TYPE", "TYPE命令"],
        "display_answer": "TYPE",
        "explanation": "DOS 中 `type [d:][path][filename]` 命令的功能是显示指定文件的内容。`dir` 列出目录清单，`cd` 改变当前目录，`MD` 建立子目录，`RD` 删除空子目录，`tree` 显示树状目录，`COPY` 复制文件。",
    },
]

SHORT_ANSWER: list[dict[str, Any]] = [
    {
        "id": "A01",
        "chapter": "第1章 · 操作系统的作用",
        "question": "操作系统的作用有哪些？",
        "answer": """操作系统的作用主要有三个方面：

1. **作为用户与计算机硬件系统之间的接口**：OS 处于用户与计算机硬件系统之间，用户通过 OS 使用计算机系统，例如通过命令、图形界面或系统调用请求 OS 服务。
2. **作为计算机系统资源的管理者**：对处理机、存储器、I/O 设备和文件（数据和程序）四类资源进行有效管理。
   - 处理机管理：分配和控制处理机；
   - 存储器管理：内存的分配与回收；
   - 设备管理：I/O 设备的分配（回收）与操纵；
   - 文件管理：实现对文件的存取、共享和保护。
3. **实现了对计算机资源的抽象**：在裸机上覆盖 I/O 管理等软件层，隐藏物理设备的实现细节，向上提供数据结构与操作命令（如 read、write），方便用户使用。

**评分要点**：答出“接口、资源管理者、资源抽象”三点，并对资源管理者管理的四类资源作简要说明。""",
    },
    {
        "id": "A02",
        "chapter": "第2章 · 进程的基本状态及转换",
        "question": "试说明进程在三种基本状态之间转换的典型原因。",
        "answer": """进程的三种基本状态是**就绪**、**执行（运行）**和**阻塞（等待）**。典型转换原因如下：

1. **就绪 → 执行**：调度程序从就绪队列中选择一个进程，把处理机分配给它，该进程由就绪态转为执行态。
2. **执行 → 就绪**：正在执行的进程时间片用完，或被更高优先级的进程抢占，被迫让出处理机，回到就绪队列。
3. **执行 → 阻塞**：正在执行的进程因等待某事件（如请求 I/O、等待资源、等待数据到达）而无法继续执行，主动调用阻塞原语转入阻塞态。
4. **阻塞 → 就绪**：阻塞进程所等待的事件已经发生（如 I/O 完成、资源可用），由有关进程调用唤醒原语将其唤醒，状态由阻塞转为就绪并插入就绪队列。

**注意**：阻塞态不能直接转为执行态；就绪态也不能直接转为阻塞态（必须先运行）。若考虑五种状态，还有“创建 → 就绪”和“执行 → 终止”等转换。""",
    },
    {
        "id": "A03",
        "chapter": "第3章 · 死锁",
        "question": "什么是死锁？产生死锁的必要条件是什么？",
        "answer": """**死锁的定义**：如果一组进程中的每一个进程都在等待仅由该组进程中的其他进程才能引发的事件，那么该组进程是死锁的。即多个进程因竞争资源或推进顺序不当而相互等待，若无外力作用，它们都将无法向前推进。

**产生死锁的四个必要条件**（必须同时具备）：

1. **互斥条件**：一个资源每次只能给一个进程使用（独占）。
2. **请求和保持条件**：进程在申请新资源时，保持对已占有资源的占用。
3. **不可抢占条件**：进程已获得的资源只能由占有者自愿释放，不能被强行抢占。
4. **循环等待条件**：存在进程等待队列 {P1, P2, …, Pn}，其中 Pi 等待 Pi+1 所占有的资源，Pn 等待 P1 所占有的资源。

只要上述条件中有一个不成立，死锁就不会发生。预防死锁主要破坏后三个条件；避免死锁的代表性算法是银行家算法。""",
    },
    {
        "id": "A04",
        "chapter": "第6章 · DMA 方式",
        "question": "简述 DMA 的工作过程及 DMA 的主要缺点。",
        "answer": """**DMA 的工作过程**：

1. 外设向 DMA 控制器发出 DMA 请求信号。
2. DMA 控制器向 CPU 发出请求信号。
3. CPU 执行完现行的总线周期后，向 DMA 控制器发出应答信号，并出让总线控制权。
4. DMA 控制器接管总线控制权，并向外设发出应答信号。
5. 进行 DMA 传送（数据在设备与内存之间直接传送）。
6. 数据传送完成，CPU 重新控制总线，恢复原操作。

**DMA 的主要缺点**：

1. 一个 DMA 控制器只能挂接少量的同类设备，远不能满足大型计算机系统的需要。
2. DMA 可以实现一个数据块的连续传输，但一次只能实现一块，且地址必须是连续的；如果传输多个数据块，就需要多次启动 DMA，因而产生多次中断处理。

**特点补充**：DMA 以数据块为单位传送，数据从设备直接送入内存（或相反），仅在一个或多个数据块的开始和结束时才需要 CPU 干预。""",
    },
    {
        "id": "A05",
        "chapter": "第3章 · 轮转调度算法（综合计算）",
        "question": "在分时系统中，设定时间片 q = 1，已知进程 A、B、C 的到达时间分别为 0、2、4，服务时间分别为 4、5、3。采用轮转调度算法（RR）调度，求各进程的开始时间、结束时间、周转时间、带权周转时间，以及平均周转时间和平均带权周转时间。",
        "answer": """采用 RR（q = 1）调度时，调度序列为：

`A[0,1] → A[1,2] → B[2,3] → A[3,4] → C[4,5] → B[5,6] → A[6,7] → B[7,8] → C[8,9] → B[9,10] → C[10,11] → B[11,12]`

| 进程 | 到达时间 | 服务时间 | 开始时间 | 结束时间 | 周转时间 T | 带权周转时间 W = T / Ts |
| --- | --- | --- | --- | --- | --- | --- |
| A | 0 | 4 | 0 | 7 | 7 | 7 / 4 = 1.75 |
| B | 2 | 5 | 2 | 12 | 10 | 10 / 5 = 2.00 |
| C | 4 | 3 | 5 | 11 | 7 | 7 / 3 ≈ 2.33 |

- **平均周转时间** = (7 + 10 + 7) / 3 = 8.00
- **平均带权周转时间** = (1.75 + 2.00 + 7/3) / 3 ≈ 2.03

说明：t = 0～2 时就绪队列中只有 A，所以 A 连续运行两个时间片；t = 2 时 B 到达，A 的时间片用完，此后按就绪队列轮转。周转时间 T = 结束时间 − 到达时间，带权周转时间 W = T / 服务时间。""",
    },
]

# ---------------------------------------------------------------------------
# 统计与判分辅助函数
# ---------------------------------------------------------------------------

PREFIX = {
    "single": "q_single_",
    "multi": "q_multi_",
    "tf": "q_tf_",
    "fill": "q_fill_",
    "short": "q_short_",
}

OBJECTIVE_SECTIONS: list[dict[str, Any]] = [
    {"key": "single", "label": "单选", "data": SINGLE_CHOICE, "points": 2},
    {"key": "multi", "label": "多选", "data": MULTIPLE_CHOICE, "points": 2},
    {"key": "tf", "label": "判断", "data": TRUE_FALSE, "points": 1},
    {"key": "fill", "label": "填空", "data": FILL_BLANK, "points": 1},
]
OBJECTIVE_TOTAL = sum(len(section["data"]) for section in OBJECTIVE_SECTIONS)
OBJECTIVE_FULL = sum(
    len(section["data"]) * section["points"] for section in OBJECTIVE_SECTIONS
)
SHORT_FULL = len(SHORT_ANSWER) * 4
TOTAL_QUESTIONS = OBJECTIVE_TOTAL + len(SHORT_ANSWER)


def widget_key(qtype: str, q: dict[str, Any]) -> str:
    return f"{PREFIX[qtype]}{q['id']}"


def norm_text(text: Any) -> str:
    """Normalize fill-in-the-blank answers for comparison."""
    normalized = unicodedata.normalize("NFKC", str(text)).strip().lower()
    return re.sub(r"[\s,，。.;；、:：()（）\[\]【】\"'“”‘’]", "", normalized)


def option_labels(options: list[str]) -> list[str]:
    return [f"{chr(ord('A') + i)}. {option}" for i, option in enumerate(options)]


def single_letter(value: Any) -> str:
    if value is None:
        return ""
    return str(value).split(".", 1)[0].strip()


def selected_letters(value: Any) -> set[str]:
    if not value:
        return set()
    return {str(item).split(".", 1)[0].strip() for item in value}


def get_value(qtype: str, q: dict[str, Any]) -> Any:
    return st.session_state.get(widget_key(qtype, q))


def is_answered(qtype: str, value: Any) -> bool:
    if qtype == "multi":
        return bool(value)
    if qtype in ("fill", "short"):
        return bool(str(value or "").strip())
    return value is not None


def is_correct(qtype: str, q: dict[str, Any], value: Any) -> bool:
    if qtype == "single":
        return single_letter(value) == q["answer"]
    if qtype == "multi":
        return selected_letters(value) == set(q["answer"])
    if qtype == "tf":
        expected = "正确" if q["answer"] else "错误"
        return value == expected
    if qtype == "fill":
        if not value:
            return False
        accepted = {norm_text(item) for item in q["answers"]}
        return norm_text(value) in accepted
    return False


def correct_answer_text(qtype: str, q: dict[str, Any]) -> str:
    if qtype == "single":
        index = ord(q["answer"]) - ord("A")
        return f"{q['answer']}. {q['options'][index]}"
    if qtype == "multi":
        return "；".join(
            f"{letter}. {q['options'][ord(letter) - ord('A')]}" for letter in q["answer"]
        )
    if qtype == "tf":
        return "正确" if q["answer"] else "错误"
    if qtype == "fill":
        return str(q["display_answer"])
    return ""


def compute_stats() -> tuple[dict[str, dict[str, int]], int, int, int]:
    stats: dict[str, dict[str, int]] = {}
    answered_total = 0
    score = 0
    correct_total = 0

    for section in OBJECTIVE_SECTIONS:
        qtype = section["key"]
        answered = 0
        correct = 0
        for q in section["data"]:
            value = get_value(qtype, q)
            if is_answered(qtype, value):
                answered += 1
            if is_correct(qtype, q, value):
                correct += 1
        stats[qtype] = {
            "answered": answered,
            "correct": correct,
            "total": len(section["data"]),
            "score": correct * section["points"],
            "full": len(section["data"]) * section["points"],
        }
        answered_total += answered
        correct_total += correct
        score += correct * section["points"]

    short_answered = sum(
        1 for q in SHORT_ANSWER if is_answered("short", get_value("short", q))
    )
    stats["short"] = {"answered": short_answered, "total": len(SHORT_ANSWER)}
    answered_total += short_answered
    return stats, answered_total, score, correct_total


def submit_quiz() -> None:
    st.session_state["submitted"] = True


def reset_quiz() -> None:
    prefixes = tuple(PREFIX.values())
    for key in list(st.session_state.keys()):
        if isinstance(key, str) and key.startswith(prefixes):
            del st.session_state[key]
    st.session_state["submitted"] = False


def show_objective_feedback(
    qtype: str, q: dict[str, Any], answered: bool, correct: bool
) -> None:
    answer_text = correct_answer_text(qtype, q)
    if not answered:
        st.warning(f"未作答。正确答案：{answer_text}", icon=":material/help:")
    elif correct:
        st.success("回答正确", icon=":material/check_circle:")
    else:
        st.error(f"回答错误。正确答案：{answer_text}", icon=":material/cancel:")
    st.markdown(f"**解析**：{q['explanation']}")


# ---------------------------------------------------------------------------
# 题目渲染
# ---------------------------------------------------------------------------


def render_single(index: int, q: dict[str, Any], mode: str, submitted: bool) -> None:
    labels = option_labels(q["options"])
    with st.container(border=True):
        st.caption(q["chapter"])
        st.markdown(f"**{index}.** {q['question']}")
        value = st.radio(
            f"单项选择题第 {index} 题",
            options=labels,
            index=None,
            key=widget_key("single", q),
            label_visibility="collapsed",
        )
        answered = is_answered("single", value)
        correct = is_correct("single", q, value)
        if submitted or (mode == "练习模式" and answered):
            show_objective_feedback("single", q, answered, correct)


def render_multi(index: int, q: dict[str, Any], mode: str, submitted: bool) -> None:
    labels = option_labels(q["options"])
    with st.container(border=True):
        st.caption(q["chapter"])
        st.markdown(f"**{index}.** {q['question']}")
        value = st.pills(
            f"多项选择题第 {index} 题（可多选）",
            options=labels,
            selection_mode="multi",
            default=None,
            key=widget_key("multi", q),
            label_visibility="collapsed",
            wrap=True,
        )
        value = value or []
        answered = is_answered("multi", value)
        correct = is_correct("multi", q, value)
        if submitted or (mode == "练习模式" and answered):
            show_objective_feedback("multi", q, answered, correct)


def render_tf(index: int, q: dict[str, Any], mode: str, submitted: bool) -> None:
    with st.container(border=True):
        st.caption(q["chapter"])
        st.markdown(f"**{index}.** {q['question']}")
        value = st.segmented_control(
            f"判断题第 {index} 题",
            options=["正确", "错误"],
            default=None,
            key=widget_key("tf", q),
            label_visibility="collapsed",
        )
        answered = is_answered("tf", value)
        correct = is_correct("tf", q, value)
        if submitted or (mode == "练习模式" and answered):
            show_objective_feedback("tf", q, answered, correct)


def render_fill(index: int, q: dict[str, Any], mode: str, submitted: bool) -> None:
    with st.container(border=True):
        st.caption(q["chapter"])
        st.markdown(f"**{index}.** {q['question']}")
        value = st.text_input(
            f"填空题第 {index} 题",
            key=widget_key("fill", q),
            placeholder="请输入答案",
            label_visibility="collapsed",
        )
        answered = is_answered("fill", value)
        correct = is_correct("fill", q, value)
        if submitted:
            show_objective_feedback("fill", q, answered, correct)
        elif mode == "练习模式":
            with st.expander("查看答案解析", expanded=False):
                show_objective_feedback("fill", q, answered, correct)


def render_short(index: int, q: dict[str, Any], mode: str, submitted: bool) -> None:
    with st.container(border=True):
        st.caption(q["chapter"])
        st.markdown(f"**{index}.** {q['question']}")
        st.text_area(
            f"简答题第 {index} 题作答",
            key=widget_key("short", q),
            height=140,
            placeholder="请写出要点，可分条作答…",
            label_visibility="collapsed",
        )
        if mode == "练习模式" or submitted:
            if submitted:
                st.caption("简答题不参与自动评分，请对照以下参考答案与评分要点自评。")
            with st.expander("参考答案与评分要点", expanded=submitted):
                st.markdown(q["answer"])
        else:
            st.caption("考试模式：交卷后可查看参考答案与评分要点。")


# ---------------------------------------------------------------------------
# 页面
# ---------------------------------------------------------------------------

stats, answered_total, objective_score, objective_correct = compute_stats()
submitted = bool(st.session_state.get("submitted", False))

with st.sidebar:
    st.header("答题设置")
    mode = st.segmented_control(
        "答题模式",
        options=MODE_OPTIONS,
        default=MODE_OPTIONS[0],
        key="mode",
        required=True,
        width="stretch",
        help="练习模式：选择题、判断题作答后立即显示解析，填空题可手动展开答案解析；考试模式：点击“提交并批改”后统一查看。",
    )
    mode = mode or MODE_OPTIONS[0]
    st.caption("练习模式：客观题作答后即时反馈；填空题可手动展开答案解析。考试模式：交卷后统一批改。")

    st.divider()
    st.subheader("答题进度")
    progress_value = answered_total / TOTAL_QUESTIONS if TOTAL_QUESTIONS else 0.0
    st.progress(
        progress_value,
        text=f"已作答 {answered_total} / {TOTAL_QUESTIONS} 题",
    )
    st.caption(
        f"单选 {stats['single']['answered']}/20 · 多选 {stats['multi']['answered']}/10 · "
        f"判断 {stats['tf']['answered']}/10 · 填空 {stats['fill']['answered']}/10 · "
        f"简答 {stats['short']['answered']}/5"
    )

    st.divider()
    st.button(
        "提交并批改",
        key="submit_btn",
        icon=":material/fact_check:",
        type="primary",
        width="stretch",
        on_click=submit_quiz,
    )
    st.button(
        "重新开始",
        key="reset_btn",
        icon=":material/restart_alt:",
        width="stretch",
        on_click=reset_quiz,
    )
    if submitted:
        st.metric("客观题得分", f"{objective_score} / {OBJECTIVE_FULL}")
    st.caption("客观题满分 80 分自动批改；简答题 20 分请对照参考答案自评。")

st.title("操作系统期末复习测验")
st.caption(
    "依据课程课件与《期末复习范围.docx》整理 · "
    f"共 {TOTAL_QUESTIONS} 题 · 满分 100 分"
)
st.caption(
    "分值：单选 20×2=40 · 多选 10×2=20（全部选对得分） · 判断 10×1=10 · "
    "填空 10×1=10 · 简答 5×4=20"
)

if submitted:
    with st.container(border=True):
        st.subheader("成绩单")
        col1, col2, col3 = st.columns(3)
        accuracy = objective_correct / OBJECTIVE_TOTAL if OBJECTIVE_TOTAL else 0.0
        col1.metric("客观题得分", f"{objective_score} / {OBJECTIVE_FULL}")
        col2.metric("答对题数", f"{objective_correct} / {OBJECTIVE_TOTAL}")
        col3.metric("正确率", f"{accuracy:.0%}")
        breakdown = " · ".join(
            f"{section['label']} {stats[section['key']]['score']}/{stats[section['key']]['full']}"
            for section in OBJECTIVE_SECTIONS
        )
        st.caption(f"分项得分：{breakdown}")
        st.caption("简答题共 5 题、20 分，不参与自动评分，请对照每题参考答案与评分要点自评。")
elif mode == "考试模式":
    st.info(
        "当前为考试模式：全部作答后点击左侧“提交并批改”，即可查看得分、答案与解析。",
        icon=":material/edit_note:",
    )

tabs = st.tabs(
    [
        "单项选择题（20 题）",
        "多项选择题（10 题）",
        "判断题（10 题）",
        "填空题（10 题）",
        "简答题（5 题）",
    ]
)

with tabs[0]:
    st.caption("共 20 题，每题 2 分，合计 40 分。请从四个选项中选出唯一正确答案。")
    for index, question in enumerate(SINGLE_CHOICE, start=1):
        render_single(index, question, mode, submitted)

with tabs[1]:
    st.caption("共 10 题，每题 2 分，合计 20 分。每题有多个正确选项，全部选对才得分。")
    for index, question in enumerate(MULTIPLE_CHOICE, start=1):
        render_multi(index, question, mode, submitted)

with tabs[2]:
    st.caption("共 10 题，每题 1 分，合计 10 分。请判断每小题的说法是否正确。")
    for index, question in enumerate(TRUE_FALSE, start=1):
        render_tf(index, question, mode, submitted)

with tabs[3]:
    st.caption("共 10 题，每题 1 分，合计 10 分。答案不区分大小写和空格；练习模式下可展开查看答案解析。")
    for index, question in enumerate(FILL_BLANK, start=1):
        render_fill(index, question, mode, submitted)

with tabs[4]:
    st.caption("共 5 题，每题 4 分，合计 20 分。简答题不参与自动评分，请对照参考答案与评分要点自评。")
    for index, question in enumerate(SHORT_ANSWER, start=1):
        render_short(index, question, mode, submitted)
