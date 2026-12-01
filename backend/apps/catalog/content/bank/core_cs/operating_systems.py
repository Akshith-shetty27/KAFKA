"""Operating systems: 40 more questions (processes, scheduling, synchronization, deadlocks, memory)."""

from . import concept, mcq

QUESTIONS = [
    # ---------------------------------------------------------------- multiple choice
    mcq(
        "os-kernel-mode-mcq", "What runs in kernel mode?",
        "Which of these normally runs in kernel mode?",
        ["A text editor", "A device driver", "A web browser", "A compiler"], "B",
        """
        Device drivers talk directly to hardware, so (in a monolithic kernel like Linux) they run in
        **kernel mode** with full privileges. Ordinary applications run in **user mode** and must ask the
        kernel for hardware access through system calls.
        """,
    ),
    mcq(
        "os-system-call-mcq", "What is a system call?",
        "A system call is…",
        [
            "A function call between two user programs",
            "The way a user program asks the kernel for a service, such as reading a file",
            "A hardware interrupt from the disk",
            "A call to a library like printf",
        ], "B",
        """
        A **system call** (`read`, `write`, `fork`, `open`) switches from user mode to kernel mode so the OS
        can do privileged work for the program. Library functions such as `printf` eventually *use* system
        calls (`write`) but aren't system calls themselves.
        """,
    ),
    mcq(
        "os-pcb-mcq", "Where is a process's state saved?",
        "During a context switch, where does the OS save a process's registers, program counter and state?",
        ["In the page table", "In the Process Control Block (PCB)", "In the TLB", "On the disk swap area"], "B",
        """
        Every process has a **PCB**: PID, state, program counter, CPU registers, scheduling info, memory
        information (page table pointer) and open files. The OS saves the running process into its PCB
        and loads the next one's from its PCB.
        """,
    ),
    mcq(
        "os-thread-switch-mcq", "Cheaper context switch",
        "Which context switch is usually cheaper?",
        [
            "Between two threads of the same process",
            "Between two different processes",
            "Both cost exactly the same",
            "Neither involves saving registers",
        ], "A",
        """
        Threads of one process **share the address space**, so the OS swaps only registers and stack
        pointer. Switching processes also changes the page tables, which flushes (or tags) the **TLB** and
        hurts cache locality.
        """,
    ),
    mcq(
        "os-convoy-mcq", "The convoy effect",
        "The convoy effect — short processes stuck waiting behind one long process — is a problem of which scheduling algorithm?",
        ["Round robin", "First-come, first-served (FCFS)", "Shortest job first", "Multilevel feedback queue"], "B",
        """
        In **FCFS**, a long CPU-bound job at the front makes every short job behind it wait, like cars behind
        a slow truck. Preemptive algorithms such as round robin avoid it.
        """,
    ),
    mcq(
        "os-sjf-optimal-mcq", "Minimum average waiting time",
        "Which non-preemptive algorithm gives the minimum average waiting time for a set of jobs available at the same time?",
        ["FCFS", "Shortest job first (SJF)", "Priority scheduling", "Round robin"], "B",
        """
        Running shorter jobs first means fewer jobs wait behind long ones, so **SJF** is provably optimal for
        average waiting time. The catch: burst lengths aren't known in advance (they're estimated), and long
        jobs can starve.
        """,
    ),
    mcq(
        "os-fcfs-waiting-mcq", "FCFS average waiting time",
        "Processes arrive at time 0 in the order P1 (burst 24), P2 (burst 3), P3 (burst 3). What is the average waiting time under FCFS?",
        ["3", "17", "13", "10"], "B",
        """
        P1 waits 0, P2 waits 24, P3 waits 27. Average = (0 + 24 + 27) / 3 = **17**.
        Run the short ones first (P2, P3, P1) and it drops to (0 + 3 + 6) / 3 = 3 — the convoy effect in numbers.
        """,
    ),
    mcq(
        "os-sjf-waiting-mcq", "SJF average waiting time",
        "Four jobs arrive at time 0 with bursts 6, 8, 7 and 3. What is the average waiting time under non-preemptive SJF?",
        ["7", "10.25", "6", "8"], "A",
        """
        SJF order: 3, 6, 7, 8. Waiting times: 0, 3, 9, 16. Average = 28 / 4 = **7**.
        """,
        "medium",
    ),
    mcq(
        "os-aging-mcq", "Preventing starvation",
        "In priority scheduling, which technique stops low-priority processes from waiting forever?",
        ["Paging", "Aging", "Swapping", "Thrashing"], "B",
        """
        **Aging** slowly raises the priority of a process the longer it waits, so eventually it runs.
        Without it, a steady stream of high-priority work can **starve** low-priority processes.
        """,
    ),
    mcq(
        "os-coffman-mcq", "Not a deadlock condition",
        "Which of these is **not** one of the four necessary conditions for deadlock?",
        ["Mutual exclusion", "Hold and wait", "Preemption", "Circular wait"], "C",
        """
        The four (Coffman) conditions are mutual exclusion, hold and wait, **no preemption** and circular
        wait. *Preemption* — being able to take a resource away — actually **breaks** deadlock.
        """,
    ),
    mcq(
        "os-race-condition-mcq", "Race condition",
        "A race condition occurs when…",
        [
            "Two processes compete for the CPU",
            "The result depends on the unpredictable order in which threads access shared data",
            "A process runs faster than expected",
            "The scheduler picks the shortest job",
        ], "B",
        """
        Example: two threads run `count++` (read, add, write) at once; both read 5 and both write 6 — one
        increment is lost. Protect the **critical section** with a mutex or use atomic operations.
        """,
    ),
    mcq(
        "os-critical-section-mcq", "Critical-section requirements",
        "A correct solution to the critical-section problem must satisfy all of these **except**…",
        ["Mutual exclusion", "Progress", "Bounded waiting", "Maximum CPU utilisation"], "D",
        """
        The three requirements: **mutual exclusion** (one process inside at a time), **progress** (if no one
        is inside, a waiting process can enter without indefinite delay) and **bounded waiting** (a limit on
        how many times others can go first). Throughput isn't one of them.
        """,
    ),
    mcq(
        "os-semaphore-value-mcq", "Counting semaphore value",
        "A counting semaphore starts at 5. Then 7 `wait()` (P) and 3 `signal()` (V) operations are performed. What is its final value?",
        ["1", "-1", "2", "15"], "A",
        """
        Each `wait` subtracts 1 and each `signal` adds 1: 5 − 7 + 3 = **1**. (In implementations that let
        the value go negative, a negative value is the number of blocked processes.)
        """,
    ),
    mcq(
        "os-page-fault-mcq", "When does a page fault happen?",
        "A page fault occurs when…",
        [
            "A page has a bug in it",
            "A process accesses a page that is not currently in main memory",
            "The TLB is full",
            "Two processes share a page",
        ], "B",
        """
        The page-table entry's valid bit is off, so the hardware traps to the OS. The OS finds the page on
        disk, picks a free frame (evicting a page if needed), loads it, updates the page table and restarts
        the instruction.
        """,
    ),
    mcq(
        "os-fifo-faults-mcq", "FIFO page faults",
        "Reference string 7, 0, 1, 2, 0, 3, 0, 4 with 3 frames, initially empty. How many page faults does FIFO cause?",
        ["6", "7", "8", "5"], "B",
        """
        7 F [7] · 0 F [7,0] · 1 F [7,0,1] · 2 F evict 7 → [0,1,2] · 0 hit · 3 F evict 0 → [1,2,3] ·
        0 F evict 1 → [2,3,0] · 4 F evict 2 → [3,0,4]. Total = **7** faults.
        """,
        "medium",
    ),
    mcq(
        "os-lru-faults-mcq", "LRU page faults",
        "Same reference string 7, 0, 1, 2, 0, 3, 0, 4 with 3 frames. How many page faults does LRU cause?",
        ["6", "7", "5", "8"], "A",
        """
        7 F · 0 F · 1 F · 2 F (evict 7, least recently used) → [0,1,2] · 0 hit · 3 F (evict 1) → [0,2,3] ·
        0 hit · 4 F (evict 2) → [0,3,4]. Total = **6** faults — one fewer than FIFO, because LRU keeps the
        frequently used page 0.
        """,
        "medium",
    ),
    mcq(
        "os-tlb-mcq", "What is the TLB?",
        "The Translation Lookaside Buffer (TLB) is…",
        [
            "A cache of recent page-table entries (page → frame translations)",
            "A buffer for disk writes",
            "The kernel's list of processes",
            "A queue of ready threads",
        ], "A",
        """
        Without a TLB every memory access needs an extra memory access to read the page table. The
        **TLB** is a small, fast hardware cache of recent translations; a TLB hit skips the page-table walk.
        """,
    ),
    mcq(
        "os-internal-fragmentation-mcq", "Fragmentation in paging",
        "Paging with fixed-size pages can suffer from…",
        ["External fragmentation", "Internal fragmentation", "Both equally", "Neither"], "B",
        """
        A process rarely fills its last page exactly; the unused part of that page is **internal
        fragmentation**. Paging removes **external** fragmentation, because any free frame can hold any page.
        """,
    ),
    mcq(
        "os-page-count-mcq", "Number of pages",
        "With 32-bit logical addresses and a 4 KB page size, how many pages can a process's address space have?",
        ["2¹²", "2²⁰", "2³²", "2¹⁰"], "B",
        """
        4 KB = 2¹² bytes, so 12 bits are the offset. The remaining 32 − 12 = 20 bits are the page number:
        **2²⁰** (about a million) pages.
        """,
        "medium",
    ),
    mcq(
        "os-zombie-mcq", "Zombie process",
        "A zombie process is one that…",
        [
            "Uses 100% CPU forever",
            "Has finished, but its parent hasn't yet read its exit status with wait()",
            "Lost its parent and was adopted by init",
            "Is stuck waiting for I/O",
        ], "B",
        """
        A finished process keeps a small entry in the process table until the parent calls `wait()` to
        collect its exit status — until then it's a **zombie**. A process whose parent died first is an
        **orphan**, adopted by `init` / `systemd`, which reaps it.
        """,
    ),
    mcq(
        "os-fork-count-mcq", "Counting processes after fork",
        "How many processes exist (including the original) after this runs?\n\n```c\nfork();\nfork();\nfork();\n```",
        ["3", "4", "6", "8"], "D",
        """
        Each `fork()` doubles the number of processes: 1 → 2 → 4 → **8**. In general *n* forks in sequence
        give 2ⁿ processes.
        """,
    ),
    mcq(
        "os-thrashing-cause-mcq", "What causes thrashing?",
        "Thrashing happens when…",
        [
            "The CPU is too fast for the disk",
            "Processes don't have enough frames for their working sets, so they page constantly",
            "Too many threads share a lock",
            "The TLB is too large",
        ], "B",
        """
        If the frames given to processes are smaller than their **working sets**, almost every access
        faults; the CPU sits idle waiting for the disk. Adding more processes makes it worse. Fix: run fewer
        processes, or allocate frames by working set / page-fault frequency.
        """,
    ),
    mcq(
        "os-sstf-mcq", "Disk scheduling and starvation",
        "Which disk scheduling algorithm can starve requests far from the current head position?",
        ["FCFS", "SSTF (shortest seek time first)", "SCAN", "C-SCAN"], "B",
        """
        **SSTF** always serves the nearest request, so if new nearby requests keep arriving, a far one can
        wait indefinitely. **SCAN** (elevator) and **C-SCAN** sweep across the disk, so every request is
        eventually reached.
        """,
    ),
    mcq(
        "os-dma-mcq", "Direct memory access",
        "What does DMA (direct memory access) let a device such as a disk controller do?",
        [
            "Run user programs in kernel mode",
            "Transfer a block of data to or from memory without the CPU copying each byte",
            "Translate virtual addresses",
            "Schedule processes",
        ], "B",
        """
        Without DMA, the CPU copies every byte of an I/O transfer itself. With **DMA**, the CPU sets up the
        transfer (address, size), the controller moves the whole block, and raises **one interrupt** when it's
        done — the CPU is free for other work meanwhile.
        """,
    ),
    mcq(
        "os-interrupt-mcq", "Handling a hardware interrupt",
        "A keyboard raises a hardware interrupt while a program is running. What does the CPU do?",
        [
            "Ignores it until the program finishes",
            "Saves the current state and jumps to the interrupt handler found through the interrupt vector table",
            "Restarts the computer",
            "Kills the running program",
        ], "B",
        """
        The CPU finishes the current instruction, saves the program counter and registers, switches to kernel
        mode and runs the **interrupt service routine** for that interrupt number (looked up in the **interrupt
        vector table**). Afterwards it restores the state and the program continues as if nothing happened.
        """,
    ),
    # ---------------------------------------------------------------- explain in your own words
    concept(
        "os-what-is-an-os", "What does an operating system do?",
        "What is an operating system and what are its main jobs? What is the kernel?",
        """
        An OS is the software layer between applications and hardware. Its jobs:

        - **Process management** — create, schedule and terminate processes and threads.
        - **Memory management** — give each process its own address space (virtual memory).
        - **File systems** — organise data on disk into files and directories.
        - **Device management** — drivers for disks, network cards, keyboards.
        - **Security and protection** — users, permissions, isolation between processes.

        The **kernel** is the core that runs in privileged mode and does this work; shells, utilities and
        GUIs sit on top of it.
        """,
    ),
    concept(
        "os-process-states", "Process states",
        "Draw (or describe) the process state diagram and what causes each transition.",
        """
        - **New** → **Ready**: the process is created and loaded.
        - **Ready** → **Running**: the scheduler dispatches it to a CPU.
        - **Running** → **Ready**: its time slice ends or a higher-priority process preempts it.
        - **Running** → **Waiting** (blocked): it requests I/O or waits on an event or lock.
        - **Waiting** → **Ready**: the I/O completes or the event happens.
        - **Running** → **Terminated**: it exits; the parent collects its status.
        """,
    ),
    concept(
        "os-user-vs-kernel-mode", "User mode vs kernel mode",
        "What are user mode and kernel mode, and why does the CPU have both?",
        """
        - **User mode** — restricted: can't execute privileged instructions or touch hardware or other
          processes' memory directly. Applications run here.
        - **Kernel mode** — full access to hardware and memory. The OS kernel runs here.

        A mode bit in the CPU records which is active. The switch to kernel mode happens only through
        controlled entry points — **system calls, interrupts and exceptions** — so a buggy or malicious
        program can't crash the machine or read another process's data.
        """,
    ),
    concept(
        "os-ipc", "Inter-process communication",
        "How can two processes communicate? Compare the main IPC mechanisms.",
        """
        Processes have separate address spaces, so the OS provides channels:

        - **Pipes** — one-way byte stream, usually parent ↔ child (`ls | grep txt`). Named pipes (FIFOs) work between unrelated processes.
        - **Message queues** — the kernel holds discrete messages; senders and receivers don't need to run at the same time.
        - **Shared memory** — fastest: both map the same memory, but you must synchronise yourself (semaphores / mutexes).
        - **Sockets** — work across machines too (that's how a browser talks to a server).
        - **Signals** — tiny notifications like `SIGKILL`, `SIGINT`.
        """,
    ),
    concept(
        "os-preemptive-vs-nonpreemptive", "Preemptive vs non-preemptive scheduling",
        "What is the difference between preemptive and non-preemptive scheduling? Give examples.",
        """
        - **Non-preemptive** — once a process gets the CPU it keeps it until it finishes or blocks.
          Examples: FCFS, non-preemptive SJF. Simple, but one long job can hold everyone up.
        - **Preemptive** — the OS can take the CPU away (timer interrupt, higher-priority arrival).
          Examples: round robin, SRTF (preemptive SJF), preemptive priority.

        Modern desktop and server OSes are preemptive for responsiveness, at the cost of context-switch
        overhead and the need to protect shared data.
        """,
    ),
    concept(
        "os-producer-consumer", "Producer–consumer with semaphores",
        "Explain the bounded-buffer (producer–consumer) problem and solve it with semaphores.",
        """
        A producer puts items into a buffer of size N; a consumer takes them out. The producer must wait
        when the buffer is full, the consumer when it's empty, and they mustn't edit the buffer at once.

        Three semaphores: `empty = N`, `full = 0`, `mutex = 1`.

        ```text
        producer:                consumer:
          wait(empty)              wait(full)
          wait(mutex)              wait(mutex)
          add item                 remove item
          signal(mutex)            signal(mutex)
          signal(full)             signal(empty)
        ```

        Order matters: taking `mutex` *before* `empty` can deadlock (the producer holds the lock while
        waiting for space the consumer can't make).
        """,
        "medium",
    ),
    concept(
        "os-deadlock-handling", "Ways to handle deadlock",
        "What are the four ways an OS can deal with deadlocks?",
        """
        - **Prevention** — make one Coffman condition impossible, e.g. always take locks in a fixed global
          order (no circular wait) or request everything at once (no hold-and-wait).
        - **Avoidance** — grant a request only if the system stays in a *safe state* (Banker's algorithm);
          needs maximum demands in advance.
        - **Detection and recovery** — let deadlocks happen, find cycles in the wait-for graph, then kill or
          roll back a process.
        - **Ignore it** (ostrich algorithm) — what Linux and Windows mostly do for application deadlocks;
          rare enough that the cost of prevention isn't worth it.
        """,
    ),
    concept(
        "os-spinlock-vs-mutex", "Spinlock vs mutex",
        "When would you use a spinlock instead of a mutex?",
        """
        - **Spinlock** — a waiting thread loops ("spins") checking the lock. No context switch, but burns
          CPU. Good when the lock is held for a *very short* time and on multi-core systems; used inside
          kernels (e.g. in interrupt handlers, where sleeping isn't allowed).
        - **Mutex** (sleeping lock) — a waiting thread is put to sleep and woken later. Costs two context
          switches, but frees the CPU. Good when the lock may be held for longer.

        On a single core, spinning is pointless: the holder can't run while you spin.
        """,
        "medium",
    ),
    concept(
        "os-logical-vs-physical-address", "Logical vs physical addresses",
        "What is the difference between a logical and a physical address, and who translates between them?",
        """
        - **Logical (virtual) address** — what the program uses; every process sees its own space starting at 0.
        - **Physical address** — the actual location in RAM.

        The **MMU** (memory management unit) translates on every access using the process's page table
        (page number → frame number, offset unchanged), with the **TLB** caching recent translations.
        This gives isolation (a process can't even name another's memory) and lets programs be loaded
        anywhere.
        """,
    ),
    concept(
        "os-page-replacement", "Page replacement algorithms",
        "Compare FIFO, LRU and Optimal page replacement.",
        """
        When memory is full and a page fault occurs, one page must be evicted:

        - **FIFO** — evict the oldest loaded page. Simple, but may evict a heavily used page, and suffers
          **Belady's anomaly** (more frames can mean *more* faults).
        - **LRU** — evict the page not used for the longest time. Close to optimal in practice; exact LRU is
          costly, so OSes approximate it (clock / second-chance algorithm).
        - **Optimal (OPT)** — evict the page used farthest in the future. Fewest faults possible, but needs
          the future, so it's only a benchmark.
        """,
    ),
    concept(
        "os-demand-paging", "Demand paging",
        "What is demand paging and why is it useful?",
        """
        With **demand paging**, a page is loaded into RAM only when the program first touches it (a page
        fault brings it in), not when the program starts.

        Benefits: faster start-up, less memory per process, more processes in memory at once, and programs
        larger than RAM can run. Pages never used (error-handling code, unused features) are never loaded.

        Cost: page faults are slow (a disk read). It works because of **locality of reference** — programs use
        a small set of pages at a time.
        """,
    ),
    concept(
        "os-fragmentation", "Internal vs external fragmentation",
        "Explain internal and external fragmentation and how each is reduced.",
        """
        - **Internal** — wasted space *inside* an allocated block, because blocks come in fixed sizes. A
          process needing 13 KB with 4 KB pages wastes 3 KB of its last page. Reduced with smaller pages / blocks.
        - **External** — enough free memory in total, but split into holes too small to use. Happens with
          variable-size (contiguous) allocation. Reduced with **compaction** (moving processes together) or
          by avoiding contiguity altogether with **paging**.
        """,
    ),
    concept(
        "os-monolithic-vs-microkernel", "Monolithic kernel vs microkernel",
        "Compare monolithic kernels and microkernels.",
        """
        - **Monolithic** (Linux) — file systems, drivers, networking and scheduling all run in kernel space.
          Fast (plain function calls), but a bug in one driver can crash the whole system.
        - **Microkernel** (MINIX, QNX, seL4) — only the essentials in the kernel (IPC, scheduling, basic
          memory); drivers and file systems run as user-space servers. More reliable and secure, but slower
          because of message passing between components.

        Many real OSes are **hybrids** (Windows NT, macOS XNU), and Linux adds flexibility with loadable modules.
        """,
        "medium",
    ),
    concept(
        "os-multiprogramming-terms", "Multiprogramming, multitasking, multiprocessing",
        "What do multiprogramming, multitasking, multithreading and multiprocessing mean?",
        """
        - **Multiprogramming** — several programs in memory; when one waits for I/O, the CPU runs another.
          Goal: keep the CPU busy.
        - **Multitasking** (time sharing) — the CPU switches between tasks so quickly that they appear to run
          together. Goal: responsiveness.
        - **Multithreading** — one process has several threads sharing its memory.
        - **Multiprocessing** — the machine has more than one CPU / core, so tasks truly run in parallel.
        """,
    ),
    concept(
        "os-dining-philosophers", "The dining philosophers problem",
        "Describe the dining philosophers problem and one way to avoid deadlock in it.",
        """
        Five philosophers sit around a table with one fork between each pair; each needs both neighbouring
        forks to eat. If all pick up their left fork at once, each waits forever for the right one — a
        **deadlock** (circular wait).

        Fixes:

        - **Resource ordering** — number the forks; everyone picks the lower-numbered one first. One
          philosopher then picks right-then-left, breaking the cycle.
        - Allow at most **four** philosophers to sit at once (a semaphore initialised to 4).
        - Pick up **both forks atomically** (only if both are free, inside a monitor).
        """,
        "medium",
    ),
]
