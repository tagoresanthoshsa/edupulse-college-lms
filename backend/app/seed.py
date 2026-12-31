import json
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from .auth import hash_password
from .models import (
    AcademicSystem,
    ActivityLog,
    Assignment,
    ChatMessage,
    ChatSession,
    Department,
    Flashcard,
    ImportantQuestion,
    Material,
    Quiz,
    QuizAttempt,
    QuizQuestion,
    Regulation,
    StudentTopicProgress,
    Subject,
    SyllabusUnit,
    Topic,
    User,
)
from .rag import index_material, index_subject_syllabus


CSE_SUBJECTS = [
    {
        "code": "CS3301",
        "title": "Data Structures",
        "semester": 3,
        "credits": 3.0,
        "subject_type": "Core Theory",
        "description": "Covers linear and non-linear data structures, trees, graphs, sorting, searching, and hashing techniques essential for efficient software engineering.",
        "objectives": [
            "Understand abstract data types (ADTs) and linear data structures.",
            "Implement tree and graph representations and traversal algorithms.",
            "Apply hashing, sorting, and searching techniques to real-world problems.",
        ],
        "outcomes": [
            "CO1: Implement linear data structures like lists, stacks, and queues.",
            "CO2: Apply binary trees, BST, and AVL trees for hierarchical data.",
            "CO3: Design graph algorithms including BFS, DFS, MST, and shortest path.",
            "CO4: Compare sorting and searching algorithms by time and space complexity.",
            "CO5: Implement collision-free hashing mechanisms for fast lookup.",
        ],
        "textbooks": [
            "Mark Allen Weiss, Data Structures and Algorithm Analysis in C, Pearson.",
            "Ellis Horowitz, Sartaj Sahni, Fundamentals of Data Structures in C.",
        ],
        "units": [
            ("Lists, Stacks and Queues", 9, "Abstract data types, linked lists, stack and queue applications.", [
                ("Abstract Data Types & List ADT", "ADTs separate logical behavior from implementation. Array-based and linked list implementations support insertion, deletion, traversal, and polynomial manipulation.", ["Array vs Linked List", "O(1) head insert", "Polynomial ADT"]),
                ("Singly, Doubly & Circular Linked Lists", "Dynamic node-based structures storing data and pointers to next/previous nodes enabling flexible memory allocation without contiguous blocks.", ["Node structure", "Pointer updates", "Reverse traversal"]),
                ("Stack ADT & Applications", "LIFO linear structure supporting push, pop, and peek in O(1) time. Used for infix-to-postfix conversion, expression evaluation, balancing symbols, and recursion.", ["LIFO", "Postfix evaluation", "Call stack"]),
                ("Queue ADT & Circular Queues", "FIFO structure supporting enqueue and dequeue. Circular queues prevent wasted array slots; priority queues serve highest-priority elements first.", ["FIFO", "Circular modulo index", "CPU scheduling"]),
            ]),
            ("Trees", 9, "Hierarchical structures including binary trees, BST, AVL trees, and heaps.", [
                ("Binary Trees & Traversals", "Tree nodes with at most two children. Inorder (L-R-R), Preorder, and Postorder traversals explore hierarchical data systematically in O(n) time.", ["Inorder sorted BST", "Expression trees", "Height & depth"]),
                ("Binary Search Trees (BST)", "Ordered binary tree where left subtree values are smaller and right subtree values are greater, giving O(log n) average search, insert, and delete.", ["Search property", "Successor deletion", "Skewed worst case O(n)"]),
                ("AVL Trees & Rotations", "Self-balancing BST maintaining balance factor in {-1, 0, +1} via LL, RR, LR, and RL rotations ensuring guaranteed O(log n) operations.", ["Balance factor", "Single & double rotations", "Height balanced"]),
                ("Binary Heaps & Priority Queues", "Complete binary tree satisfying min-heap or max-heap ordering, stored compactly in arrays for O(log n) insert/extract and O(n) heapify.", ["Heapify", "Priority queue", "Heap sort"]),
            ]),
            ("Graphs", 9, "Graph representations, traversals, topological sort, MST, and shortest paths.", [
                ("Graph Representations (Matrix & List)", "Adjacency matrix uses O(V^2) space ideal for dense graphs; adjacency list uses O(V+E) space ideal for sparse networks.", ["Directed/Undirected", "Weighted edges", "Sparse vs Dense"]),
                ("BFS and DFS Traversals", "Breadth-First Search uses a queue for shortest unweighted paths; Depth-First Search uses a stack/recursion for cycle detection and topological sorting.", ["Queue vs Stack", "O(V+E) complexity", "Connected components"]),
                ("Minimum Spanning Trees (Prim & Kruskal)", "Greedy algorithms finding minimum total edge weight connecting all vertices. Kruskal sorts edges using Disjoint Set Union; Prim grows from a source vertex.", ["DSU / Union-Find", "Cut property", "Network cabling"]),
                ("Dijkstra Shortest Path Algorithm", "Greedy single-source shortest path algorithm for non-negative edge weights using a min-priority queue achieving O((V+E) log V).", ["Relaxation step", "Non-negative weights", "GPS navigation"]),
            ]),
            ("Sorting and Searching", 9, "Internal and external sorting strategies and efficient search techniques.", [
                ("Linear & Binary Search", "Linear search scans sequentially in O(n). Binary search halves sorted arrays each step giving O(log n) lookup time.", ["Sorted prerequisite", "Midpoint overflow", "Divide & conquer"]),
                ("Insertion, Shell & Selection Sort", "Elementary comparison sorts. Insertion sort runs O(n) on nearly sorted arrays; Shell sort improves it using diminishing gap sequences.", ["Stable sort", "In-place", "Gap sequence"]),
                ("Merge Sort & Quick Sort", "Divide-and-conquer O(n log n) sorts. Merge sort guarantees O(n log n) with O(n) extra space; Quick sort is in-place with O(n log n) average time.", ["Partitioning", "Pivot choice", "Stability trade-off"]),
                ("Radix Sort", "Non-comparative integer sort processing digits from least significant to most significant using stable counting sort in O(d(n+k)).", ["Digit-by-digit", "Counting sort", "Linear for fixed d"]),
            ]),
            ("Hashing", 9, "Hash functions, collision resolution, rehashing, and dynamic indexing.", [
                ("Hash Functions & Load Factor", "Maps keys to array bucket indices in O(1) expected time. Load factor lambda = n/table_size governs collision rate.", ["Division method", "Uniform distribution", "Load factor"]),
                ("Separate Chaining", "Each bucket stores a linked list of colliding keys. Simple deletion and gracefully tolerates load factor > 1.", ["Bucket lists", "Memory overhead", "O(1+lambda) lookup"]),
                ("Open Addressing (Linear, Quadratic, Double)", "Resolves collisions inside the hash table via probing sequences. Linear probing suffers primary clustering; double hashing eliminates clustering.", ["Primary clustering", "Secondary clustering", "Tombstones"]),
                ("Rehashing & Extensible Hashing", "Doubling table size to the next prime when load factor exceeds 0.5-0.75 restores O(1) lookup performance.", ["Amortized O(1)", "Dynamic scaling", "Database indexes"]),
            ]),
        ],
    },
    {
        "code": "CS3492",
        "title": "Database Management Systems",
        "semester": 4,
        "credits": 3.0,
        "subject_type": "Core Theory",
        "description": "Foundations of relational databases, SQL, ER modeling, normalization, transaction concurrency control, indexing, and NoSQL architectures.",
        "objectives": [
            "Design relational schemas using ER modeling and normalization.",
            "Write complex SQL queries, joins, views, and triggers.",
            "Understand ACID transactions, concurrency control, recovery, and indexing.",
        ],
        "outcomes": [
            "CO1: Construct ER diagrams and map them cleanly to relational tables.",
            "CO2: Write SQL DDL/DML queries, nested subqueries, and stored procedures.",
            "CO3: Normalize schemas up to BCNF eliminating update anomalies.",
            "CO4: Analyze serializability, 2PL, deadlock handling, and ARIES recovery.",
            "CO5: Evaluate B+ tree indexes, query optimization, and NoSQL models.",
        ],
        "textbooks": [
            "Silberschatz, Korth, Sudarshan, Database System Concepts, McGraw Hill.",
            "Elmasri & Navathe, Fundamentals of Database Systems, Pearson.",
        ],
        "units": [
            ("Relational Databases & ER Model", 9, "DBMS architecture, data models, ER diagrams, keys, and relational algebra.", [
                ("DBMS vs File System & 3-Schema Architecture", "DBMS eliminates redundancy and ensures data independence via Physical, Logical, and View levels separated by mappings.", ["Logical independence", "Physical independence", "Catalog"]),
                ("Entity-Relationship (ER) Modeling", "Entities, attributes, relationships, cardinality ratios (1:1, 1:N, M:N), weak entities, specialization, and generalization.", ["Primary key", "Total participation", "Weak entity"]),
                ("Relational Algebra Operations", "Procedural query language with Selection, Projection, Union, Set Difference, Cartesian Product, Rename, and Joins.", ["Sigma/Pi notation", "Natural join", "Division"]),
                ("Keys & Integrity Constraints", "Super key, candidate key, primary key, foreign key, domain, entity integrity, and referential integrity rules.", ["Referential integrity", "ON DELETE CASCADE", "Candidate keys"]),
            ]),
            ("SQL & Relational Design", 9, "SQL DDL/DML, joins, aggregations, views, triggers, and embedded SQL.", [
                ("SQL Queries, Joins & Aggregations", "SELECT, INNER/LEFT/RIGHT OUTER JOIN, GROUP BY, HAVING, nested correlated subqueries, and EXISTS.", ["WHERE vs HAVING", "Aggregate functions", "Outer join"]),
                ("Views, Triggers & Stored Procedures", "Virtual tables for security and abstraction; triggers automate validation/auditing on INSERT/UPDATE/DELETE events.", ["Materialized view", "BEFORE/AFTER trigger", "PL/SQL"]),
                ("Functional Dependencies & Normalization", "Armstrong axioms, closure, canonical cover, 1NF, 2NF, 3NF, and BCNF removing insertion, update, and deletion anomalies.", ["Partial dependency", "Transitive dependency", "Lossless join"]),
                ("BCNF vs 3NF Decomposition", "BCNF guarantees zero redundancy from FDs but may lose dependency preservation; 3NF guarantees both lossless join and dependency preservation.", ["Dependency preservation", "Candidate key check", "Anomalies"]),
            ]),
            ("Transactions & Concurrency Control", 9, "ACID properties, serializability, Two-Phase Locking, and deadlocks.", [
                ("ACID Properties & Transaction States", "Atomicity, Consistency, Isolation, and Durability protect databases against failures. States: Active, Partially Committed, Committed, Failed, Aborted.", ["All-or-nothing", "Durability via WAL", "Abort & Rollback"]),
                ("Conflict & View Serializability", "Precedence graphs verify conflict serializability; acyclic precedence graph implies schedule equivalence to a serial order.", ["Read-Write conflicts", "Precedence graph", "Recoverability"]),
                ("Two-Phase Locking (2PL) & Strict 2PL", "Growing phase acquires shared/exclusive locks; shrinking phase releases them. Strict 2PL holds exclusive locks until commit preventing cascading rollbacks.", ["S/X locks", "Lock point", "Cascadeless"]),
                ("Deadlock Detection & Recovery", "Wait-for graphs detect cycles. Wait-Die (non-preemptive) and Wound-Wait (preemptive) use timestamps to prevent deadlocks.", ["Wait-for graph", "Wait-Die", "Victim selection"]),
            ]),
            ("Implementation Techniques & Indexing", 9, "RAID, file organization, B+ trees, static/dynamic hashing, and query processing.", [
                ("B+ Tree Indexing", "Balanced multi-way search tree keeping all records/pointers in linked leaf nodes for fast equality and range queries.", ["Fanout", "Sequential leaf scan", "Balanced height"]),
                ("RAID Levels & File Organization", "Striping (RAID 0), mirroring (RAID 1), striped parity (RAID 5), heap/sorted/clustered file organization.", ["Fault tolerance", "Parity", "I/O throughput"]),
                ("Query Processing & Optimization", "Parsing, relational algebra equivalence transformations, cost estimation using histograms, and join algorithms (nested loop, hash, sort-merge).", ["Push selection down", "Execution plan", "Cost-based optimizer"]),
            ]),
            ("Recovery & Advanced NoSQL Databases", 9, "Log-based recovery, ARIES, distributed DBs, CAP theorem, and NoSQL stores.", [
                ("Log-Based Recovery & ARIES", "Write-Ahead Logging (WAL), undo/redo operations, checkpoints, and ARIES Analysis, Redo, and Undo phases.", ["Steal/No-Force", "LSN", "Checkpointing"]),
                ("Distributed Databases & 2PC", "Fragmentation, replication, and Two-Phase Commit (Prepare & Commit) ensuring atomic distributed transactions.", ["Horizontal sharding", "Coordinator", "Blocking problem"]),
                ("NoSQL & CAP Theorem", "Document (MongoDB), Key-Value (Redis), Column-family (Cassandra), and Graph (Neo4j) stores trading off Consistency, Availability, and Partition tolerance.", ["CP vs AP", "Eventual consistency", "Horizontal scale"]),
            ]),
        ],
    },
    {
        "code": "CS3451",
        "title": "Operating Systems",
        "semester": 4,
        "credits": 4.0,
        "subject_type": "Core + Lab",
        "description": "Principles of modern operating systems: processes, threads, CPU scheduling, synchronization, deadlocks, memory management, virtual memory, and file systems.",
        "objectives": [
            "Explain OS structure, system calls, processes, and multithreading.",
            "Analyze CPU scheduling and process synchronization solutions.",
            "Evaluate paging, virtual memory replacement, and disk scheduling.",
        ],
        "outcomes": [
            "CO1: Compare kernel architectures and inter-process communication.",
            "CO2: Solve CPU scheduling and Banker's deadlock avoidance problems.",
            "CO3: Implement mutex, semaphore, and classic synchronization problems.",
            "CO4: Compute page faults for FIFO, LRU, and Optimal replacement.",
            "CO5: Analyze file allocation methods and disk scheduling algorithms.",
        ],
        "textbooks": [
            "Silberschatz, Galvin, Gagne, Operating System Concepts, Wiley.",
            "Andrew S. Tanenbaum, Modern Operating Systems, Pearson.",
        ],
        "units": [
            ("Computer System Overview & Processes", 9, "OS services, system calls, process states, PCB, and threads.", [
                ("OS Structures & System Calls", "Monolithic, layered, microkernel, and hybrid kernels. System calls switch execution from user mode to kernel mode via software traps.", ["Dual-mode operation", "Kernel vs User mode", "POSIX API"]),
                ("Process Control Block & States", "PCB tracks PID, program counter, registers, memory limits, and open files across New, Ready, Running, Waiting, and Terminated states.", ["Context switch", "Dispatcher latency", "fork()/exec()"]),
                ("Threads & Multithreading Models", "Lightweight execution units sharing code/data/heap within a process. Many-to-One, One-to-One, and Many-to-Many thread mapping models.", ["Shared address space", "Concurrency", "Responsiveness"]),
            ]),
            ("CPU Scheduling", 9, "Preemptive and non-preemptive scheduling criteria and algorithms.", [
                ("Scheduling Criteria & Gantt Charts", "CPU utilization, throughput, turnaround time, waiting time, and response time metrics govern scheduler design.", ["TAT = CT - AT", "WT = TAT - BT", "Preemption"]),
                ("FCFS, SJF, SRTF & Priority", "FCFS suffers convoy effect; SJF minimizes average waiting time but needs burst prediction; Priority scheduling prevents starvation via aging.", ["Convoy effect", "Aging", "Optimal avg WT"]),
                ("Round Robin Scheduling", "Time-sliced preemptive algorithm ideal for interactive time-sharing systems. Quantum size balances context-switch overhead vs response time.", ["Time quantum", "Circular ready queue", "Fairness"]),
            ]),
            ("Synchronization & Deadlocks", 9, "Critical section problem, semaphores, monitors, and Banker's algorithm.", [
                ("Critical Section & Mutex/Semaphores", "Solutions satisfy Mutual Exclusion, Progress, and Bounded Waiting. Counting/binary semaphores coordinate Producer-Consumer and Readers-Writers.", ["wait()/signal()", "Race condition", "Bounded buffer"]),
                ("Deadlock Characterization", "Four necessary Coffman conditions: Mutual Exclusion, Hold and Wait, No Preemption, and Circular Wait.", ["Resource Allocation Graph", "Cycle check", "Coffman conditions"]),
                ("Banker's Algorithm for Avoidance", "Checks whether granting a resource request keeps the system in a safe state using Allocation, Max, Need, and Available matrices.", ["Need = Max - Alloc", "Safe sequence", "Avoidance"]),
            ]),
            ("Memory & Virtual Memory Management", 9, "Contiguous allocation, paging, segmentation, TLB, and page replacement.", [
                ("Paging, Segmentation & TLB", "Paging splits memory into fixed frames eliminating external fragmentation. Translation Lookaside Buffer (TLB) caches recent page-table entries.", ["Effective Access Time", "Internal fragmentation", "Page table"]),
                ("Demand Paging & Page Replacement", "Pages load only when referenced. FIFO (Belady's anomaly), Optimal (theoretical best), and LRU minimize page fault rates.", ["Belady's anomaly", "LRU stack", "Page fault handling"]),
                ("Thrashing & Working Set Model", "Excessive paging when active processes lack sufficient frames drops CPU utilization sharply. Solved via working-set tracking.", ["Locality of reference", "Page Fault Frequency", "Swap space"]),
            ]),
            ("Storage & File Systems", 9, "Directory structures, file allocation, disk scheduling, and I/O management.", [
                ("File Allocation Methods", "Contiguous (fast sequential, external frag), Linked (no external frag, slow random), and Indexed/Inode (fast random & scalable).", ["Unix Inode", "FAT", "Extent-based"]),
                ("Disk Scheduling Algorithms", "FCFS, SSTF, SCAN (Elevator), C-SCAN, LOOK, and C-LOOK minimize total disk head seek movement.", ["Seek time", "Rotational latency", "Starvation in SSTF"]),
            ]),
        ],
    },
    {
        "code": "CS3591",
        "title": "Computer Networks",
        "semester": 5,
        "credits": 4.0,
        "subject_type": "Core + Lab",
        "description": "End-to-end networking covering OSI/TCP-IP layers, data link error/flow control, IP addressing, routing, TCP congestion control, and HTTP/DNS protocols.",
        "objectives": [
            "Understand layered networking protocols and switching concepts.",
            "Design IPv4/IPv6 subnetting schemes and compare routing algorithms.",
            "Analyze TCP reliability, flow/congestion control, and application protocols.",
        ],
        "outcomes": [
            "CO1: Explain OSI and TCP/IP stack responsibilities and HTTP/DNS flows.",
            "CO2: Apply TCP/UDP transport mechanisms and congestion control.",
            "CO3: Solve subnetting, CIDR, Dijkstra link-state, and distance-vector routing.",
            "CO4: Calculate CRC error detection and Sliding Window efficiency.",
        ],
        "textbooks": [
            "Kurose & Ross, Computer Networking: A Top-Down Approach, Pearson.",
            "Forouzan, Data Communications and Networking, McGraw Hill.",
        ],
        "units": [
            ("Introduction & Application Layer", 9, "OSI & TCP/IP models, HTTP, DNS, SMTP, FTP, and socket programming.", [
                ("OSI vs TCP/IP Reference Model", "OSI defines 7 conceptual layers; TCP/IP uses 4/5 practical internet layers with encapsulation adding headers down the stack.", ["PDU encapsulation", "End-to-end principle", "Switching"]),
                ("HTTP/1.1, HTTP/2 & HTTPS", "Stateless request-response web protocol. Persistent connections, multiplexing, status codes, cookies, and TLS encryption.", ["GET vs POST", "Keep-alive", "TLS handshake"]),
                ("DNS & Email Protocols (SMTP/IMAP)", "Hierarchical distributed directory mapping domain names to IP addresses. SMTP pushes mail; POP3/IMAP retrieve mail.", ["Root/TLD/Auth DNS", "MX record", "Caching TTL"]),
            ]),
            ("Transport Layer", 9, "UDP, TCP 3-way handshake, reliable delivery, flow and congestion control.", [
                ("UDP vs TCP", "UDP is lightweight connectionless best-effort for streaming/DNS; TCP provides ordered, reliable, byte-stream communication.", ["Checksum", "Multiplexing ports", "Header overhead"]),
                ("TCP 3-Way Handshake & Flow Control", "SYN, SYN-ACK, ACK establish full-duplex connections. Sliding window rwnd prevents sender from overflowing receiver buffer.", ["Sequence numbers", "FIN teardown", "rwnd"]),
                ("TCP Congestion Control (AIMD)", "Slow Start doubles cwnd exponentially up to ssthresh, then Congestion Avoidance grows linearly; timeout halves ssthresh.", ["cwnd", "Fast Retransmit", "Fast Recovery"]),
            ]),
            ("Network Layer", 9, "IPv4/IPv6 addressing, CIDR subnetting, NAT, and routing algorithms.", [
                ("IPv4 Subnetting & CIDR", "Classless Inter-Domain Routing replaces fixed classes with prefix masks (/24, /26) to conserve IP addresses and aggregate routes.", ["Subnet mask", "Host count 2^h - 2", "NAT"]),
                ("Distance Vector (RIP) vs Link State (OSPF)", "Bellman-Ford shares tables with neighbors (count-to-infinity risk); OSPF floods link costs and runs Dijkstra for fast convergence.", ["Count-to-infinity", "Poison reverse", "LSAs"]),
                ("BGP & Inter-Domain Routing", "Policy-based path-vector protocol connecting Autonomous Systems (AS) across the global Internet.", ["AS-PATH", "Peering", "Tier-1 ISPs"]),
            ]),
            ("Data Link Layer", 9, "Framing, CRC error detection, Go-Back-N, Selective Repeat, and CSMA/CD.", [
                ("CRC & Error Control", "Cyclic Redundancy Check appends polynomial division remainder bits detecting burst errors reliably at receivers.", ["Generator polynomial", "Modulo-2 XOR", "Hamming distance"]),
                ("ARQ: Stop-and-Wait, Go-Back-N & Selective Repeat", "Sliding window ARQ maximizes link utilization when bandwidth-delay product is high.", ["Link efficiency", "Cumulative ACK", "Out-of-order buffer"]),
                ("Ethernet & CSMA/CD / CSMA/CA", "Wired LANs detect collisions (CSMA/CD); wireless LANs avoid collisions using RTS/CTS (CSMA/CA).", ["Exponential backoff", "Hidden terminal", "MAC address"]),
            ]),
            ("Physical Layer & Network Security Basics", 9, "Transmission media, multiplexing, switching, firewalls, and TLS overview.", [
                ("Circuit vs Packet Switching", "Circuit switching reserves dedicated bandwidth; packet switching shares links statistically using store-and-forward queues.", ["Queuing delay", "FDM/TDM", "Optical fiber"]),
                ("VPNs, Firewalls & Symmetric/Asymmetric Crypto", "RSA/Diffie-Hellman key exchange paired with AES encryption secures data confidentiality and integrity.", ["Public key", "Digital signature", "Stateless vs Stateful firewall"]),
            ]),
        ],
    },
    {
        "code": "CS3401",
        "title": "Design and Analysis of Algorithms",
        "semester": 4,
        "credits": 4.0,
        "subject_type": "Core Theory",
        "description": "Rigorous algorithm design paradigms including asymptotic analysis, divide-and-conquer, greedy, dynamic programming, backtracking, branch-and-bound, and NP-completeness.",
        "objectives": [
            "Analyze algorithm complexity using asymptotic notations and recurrence relations.",
            "Solve optimization problems with greedy and dynamic programming strategies.",
            "Classify intractable problems using P, NP, NP-Hard, and NP-Complete.",
        ],
        "outcomes": [
            "CO1: Prove Big-O, Omega, Theta bounds and apply Master Theorem.",
            "CO2: Design divide-and-conquer and greedy optimal solutions.",
            "CO3: Formulate overlapping subproblems via DP tables.",
            "CO4: Apply backtracking and branch-and-bound for combinatorial search.",
            "CO5: Explain polynomial reductions and approximation algorithms.",
        ],
        "textbooks": [
            "Cormen, Leiserson, Rivest, Stein (CLRS), Introduction to Algorithms, MIT Press.",
            "Anany Levitin, Introduction to the Design and Analysis of Algorithms, Pearson.",
        ],
        "units": [
            ("Algorithm Analysis & Recurrences", 9, "Asymptotic bounds, best/worst/average cases, and Master Theorem.", [
                ("Asymptotic Notations (O, Omega, Theta)", "Formal bounds measuring growth rate of running time independent of hardware constants.", ["Upper bound O", "Tight bound Theta", "Lower bound Omega"]),
                ("Master Theorem & Recursion Trees", "Solves recurrences T(n) = aT(n/b) + f(n) across three cases directly without full induction.", ["Branching factor", "Merge sort O(n log n)", "Binary search O(log n)"]),
            ]),
            ("Brute Force & Divide and Conquer", 9, "Exhaustive search, closest pair, Strassen matrix multiplication, and quickselect.", [
                ("Divide and Conquer Paradigm", "Splits problems into independent subproblems, solves recursively, and combines results efficiently.", ["Strassen O(n^2.81)", "Merge sort", "Convex hull"]),
                ("Closest Pair & String Matching", "Geometry divide-and-conquer and KMP prefix-function linear string search avoiding redundant comparisons.", ["LPS array", "O(n+m) KMP", "Strip check"]),
            ]),
            ("Dynamic Programming & Greedy", 9, "Memoization, tabulation, knapsack, LCS, Floyd-Warshall, and Huffman coding.", [
                ("0/1 Knapsack & Longest Common Subsequence", "DP stores optimal subproblem solutions in bottom-up tables eliminating exponential recomputation.", ["Optimal substructure", "Overlapping subproblems", "O(nW)"]),
                ("Floyd-Warshall All-Pairs Shortest Path", "Dynamic programming updating shortest distances through intermediate vertices k = 1..V in O(V^3).", ["Transitive closure", "Negative cycle check", "DP matrix"]),
                ("Greedy Choice: Huffman & Fractional Knapsack", "Locally optimal greedy steps yield global optimality when greedy-choice property holds.", ["Prefix-free codes", "Value/weight ratio", "Activity selection"]),
            ]),
            ("Iterative Improvement & Backtracking", 9, "N-Queens, Subset Sum, Hamiltonian cycle, and Branch-and-Bound.", [
                ("Backtracking State-Space Trees", "Prunes infeasible partial candidate solutions early instead of generating all permutations.", ["Bounding function", "N-Queens", "Graph coloring"]),
                ("Branch and Bound for TSP & Knapsack", "Uses lower/upper cost bounds with priority queues to find optimal solutions faster than pure backtracking.", ["LCBB", "Assignment problem", "Pruning"]),
            ]),
            ("NP-Completeness & Approximation", 9, "Decision problems, P, NP, NP-Complete, reductions, and approximation ratios.", [
                ("P, NP, NP-Hard & NP-Complete", "P solvable in poly-time; NP verifiable in poly-time; NP-Complete problems reduce from SAT in poly-time.", ["Cook-Levin", "3-SAT reduction", "Vertex cover"]),
                ("Approximation Algorithms", "Near-optimal polynomial-time heuristics with provable approximation ratios for NP-Hard problems like TSP and Set Cover.", ["2-approx vertex cover", "Triangle inequality", "Greedy ratio"]),
            ]),
        ],
    },
    {
        "code": "CS3551",
        "title": "Software Engineering",
        "semester": 5,
        "credits": 3.0,
        "subject_type": "Core Theory",
        "description": "Engineering discipline of building reliable software: SDLC models, agile, requirements engineering, UML design, testing strategies, DevOps, and quality metrics.",
        "objectives": [
            "Compare prescriptive and agile software process models.",
            "Elicit requirements and produce UML architecture diagrams.",
            "Design comprehensive black-box, white-box, and regression test suites.",
        ],
        "outcomes": [
            "CO1: Select appropriate SDLC/Agile Scrum workflows for project constraints.",
            "CO2: Author clear SRS documents and UML diagrams.",
            "CO3: Compute cyclomatic complexity and design unit/integration tests.",
            "CO4: Estimate software cost and effort with COCOMO and Function Points.",
        ],
        "textbooks": [
            "Roger S. Pressman, Software Engineering: A Practitioner's Approach, McGraw Hill.",
            "Ian Sommerville, Software Engineering, Pearson.",
        ],
        "units": [
            ("Software Process & Agile Development", 9, "Waterfall, Incremental, Spiral, V-Model, Scrum, and Kanban.", [
                ("Waterfall vs Spiral vs Agile", "Waterfall suits stable requirements; Spiral adds explicit risk analysis loops; Agile delivers value iteratively in short sprints.", ["Risk-driven Spiral", "Iterative increments", "Agile Manifesto"]),
                ("Scrum Roles, Ceremonies & Artifacts", "Product Owner, Scrum Master, Dev Team; Sprint Planning, Daily Standup, Review, Retrospective; Backlog & Burndown chart.", ["2-week sprint", "Velocity", "Definition of Done"]),
            ]),
            ("Requirements Engineering", 9, "Functional vs non-functional requirements, SRS, elicitation, and use cases.", [
                ("SRS & IEEE 830 Structure", "Documents unambiguous, verifiable, traceable functional and non-functional requirements (performance, security, availability).", ["Traceability matrix", "Stakeholder interviews", "Validation"]),
                ("Use Case & Data Flow Diagrams", "Captures actor-system interactions and data transformations before committing to code.", ["Include/Extend", "Context DFD", "Level-1 DFD"]),
            ]),
            ("Software Design & Architecture", 9, "Cohesion, coupling, SOLID principles, architectural styles, and UML.", [
                ("Modularity, Cohesion & Coupling", "Aim for high functional cohesion within modules and low loose coupling across module interfaces.", ["SOLID", "Separation of concerns", "Maintainability"]),
                ("Architectural Patterns", "Layered, MVC, Client-Server, Event-Driven, and Microservices architectures balancing scalability vs complexity.", ["Microservices", "MVC", "API Gateway"]),
            ]),
            ("Software Testing & Quality Assurance", 9, "Unit, integration, system testing, white-box cyclomatic complexity, and black-box.", [
                ("White-Box & Cyclomatic Complexity", "Control-flow graph metric V(G) = E - N + 2P determines minimum independent test paths for branch coverage.", ["Basis path testing", "Statement vs Branch", "Control flow graph"]),
                ("Black-Box Testing Techniques", "Equivalence partitioning and Boundary Value Analysis (BVA) catch edge-case defects without reading internal source code.", ["BVA", "Decision table", "Regression testing"]),
            ]),
            ("Project Management & DevOps", 9, "COCOMO estimation, risk management, CI/CD, and software metrics.", [
                ("COCOMO Effort Estimation", "Estimates person-months E = a * (KLOC)^b across Organic, Semi-Detached, and Embedded project modes.", ["Function Points", "CPM/PERT", "Critical path"]),
                ("CI/CD & DevOps Culture", "Automated build, test, containerization, and continuous deployment pipelines shorten lead time and improve reliability.", ["Git branching", "Automated tests", "Observability"]),
            ]),
        ],
    },
    {
        "code": "CS3491",
        "title": "Artificial Intelligence",
        "semester": 4,
        "credits": 3.0,
        "subject_type": "Core Theory",
        "description": "Intelligent agents, uninformed and heuristic search, adversarial game playing, CSPs, propositional & first-order logic, and probabilistic reasoning.",
        "objectives": [
            "Formulate engineering problems as state-space search and CSPs.",
            "Apply A*, Minimax, and Alpha-Beta pruning effectively.",
            "Represent knowledge using logic and Bayesian networks.",
        ],
        "outcomes": [
            "CO1: Classify intelligent agent architectures and task environments.",
            "CO2: Execute BFS, DFS, UCS, and A* search with admissible heuristics.",
            "CO3: Solve game trees using Alpha-Beta pruning and backtracking CSPs.",
            "CO4: Apply resolution refutation in first-order logic.",
            "CO5: Compute exact inference in Bayesian networks.",
        ],
        "textbooks": [
            "Stuart Russell & Peter Norvig, Artificial Intelligence: A Modern Approach, Pearson.",
        ],
        "units": [
            ("Intelligent Agents & Uninformed Search", 9, "PEAS, agent types, BFS, DFS, IDS, and Uniform Cost Search.", [
                ("Intelligent Agents & PEAS", "Agents perceive via sensors and act via actuators. PEAS describes Performance, Environment, Actuators, and Sensors.", ["Reflex vs Utility-based", "Rationality", "Stochastic env"]),
                ("Uninformed Search Strategies", "BFS (complete, optimal for unit cost), DFS (low memory), Iterative Deepening (best of both), UCS (optimal weighted).", ["Completeness", "Optimality", "Time O(b^d)"]),
            ]),
            ("Heuristic & Adversarial Search", 9, "Greedy best-first, A*, admissible heuristics, Minimax, and Alpha-Beta pruning.", [
                ("A* Search & Admissibility", "Evaluates f(n) = g(n) + h(n). An admissible heuristic never overestimates true goal cost, guaranteeing optimality.", ["Consistent heuristic", "Manhattan distance", "Memory limit"]),
                ("Minimax & Alpha-Beta Pruning", "Optimal adversarial game search pruning branches that cannot affect the root minimax decision, reducing effective branching factor.", ["Cutoffs", "Move ordering", "Evaluation function"]),
            ]),
            ("Constraint Satisfaction Problems (CSP)", 9, "Backtracking, MRV, LCV, forward checking, and arc consistency (AC-3).", [
                ("CSP Heuristics (MRV & LCV)", "Minimum Remaining Values selects most constrained variable first; Least Constraining Value preserves neighbor flexibility.", ["Backtracking", "Forward checking", "AC-3"]),
            ]),
            ("Logical Reasoning & Knowledge", 9, "Propositional logic, First-Order Logic, unification, and resolution.", [
                ("Propositional & First-Order Logic", "Quantifiers (forall, exists), predicates, Modus Ponens, and Horn clauses enable expressive knowledge representation.", ["CNF conversion", "Unification", "Forward/Backward chaining"]),
            ]),
            ("Probabilistic Reasoning & Planning", 9, "Bayes rule, Bayesian networks, conditional independence, and MDPs.", [
                ("Bayesian Networks & Bayes' Rule", "Directed acyclic graphs encoding joint probability distributions factorized by conditional independence tables.", ["CPT", "Exact inference", "Markov assumption"]),
            ]),
        ],
    },
    {
        "code": "CS3493",
        "title": "Machine Learning",
        "semester": 5,
        "credits": 3.0,
        "subject_type": "Core Theory",
        "description": "Supervised, unsupervised, and ensemble learning algorithms, evaluation metrics, neural networks, SVM, and practical ML deployment pipelines.",
        "objectives": [
            "Differentiate regression, classification, and clustering tasks.",
            "Derive and train core ML models including linear/logistic regression, trees, and SVMs.",
            "Evaluate generalization with cross-validation, regularization, and bias-variance analysis.",
        ],
        "outcomes": [
            "CO1: Prepare clean feature pipelines avoiding data leakage.",
            "CO2: Implement gradient descent for linear and logistic regression.",
            "CO3: Tune decision trees, random forests, and XGBoost ensembles.",
            "CO4: Evaluate classifiers via ROC-AUC, precision, recall, and F1.",
            "CO5: Apply K-Means, hierarchical clustering, and PCA.",
        ],
        "textbooks": [
            "Tom Mitchell, Machine Learning, McGraw Hill.",
            "Aurelien Geron, Hands-On Machine Learning, O'Reilly.",
        ],
        "units": [
            ("Foundations & Regression", 9, "Bias-variance tradeoff, gradient descent, linear & polynomial regression, regularization.", [
                ("Bias-Variance Tradeoff", "High bias causes underfitting; high variance causes overfitting. Regularization (L1 Lasso / L2 Ridge) penalizes large weights.", ["Underfit vs Overfit", "Cross-validation", "Ridge/Lasso"]),
                ("Linear Regression & Gradient Descent", "Minimizes Mean Squared Error by iteratively updating weights opposite the cost gradient scaled by learning rate alpha.", ["MSE loss", "Learning rate", "Feature scaling"]),
            ]),
            ("Classification & SVM", 9, "Logistic regression, KNN, Naive Bayes, Decision Trees, and SVMs.", [
                ("Logistic Regression & Sigmoid", "Maps linear scores through sigmoid into probabilities optimized via Binary Cross-Entropy log-loss.", ["Decision boundary", "Precision/Recall", "F1-score"]),
                ("Support Vector Machines & Kernel Trick", "Finds maximum-margin hyperplane separating classes. RBF and polynomial kernels enable non-linear separation.", ["Support vectors", "Soft margin C", "RBF kernel"]),
            ]),
            ("Ensemble Methods", 9, "Bagging, Random Forest, AdaBoost, and Gradient Boosting.", [
                ("Bagging vs Boosting", "Random Forest averages decorrelated deep trees reducing variance; Boosting trains sequential trees correcting prior residuals reducing bias.", ["Feature bagging", "Residual fitting", "XGBoost"]),
            ]),
            ("Unsupervised Learning & PCA", 9, "K-Means, DBSCAN, hierarchical clustering, and dimensionality reduction.", [
                ("K-Means & Elbow Method", "Iteratively assigns points to nearest centroid and updates centroids minimizing within-cluster inertia.", ["Silhouette score", "K-Means++", "Centroid init"]),
                ("Principal Component Analysis (PCA)", "Projects high-dimensional data onto orthogonal eigenvectors capturing maximum variance using covariance matrix decomposition.", ["Eigenvalues", "Explained variance", "Whitening"]),
            ]),
            ("Neural Networks & Evaluation", 9, "Perceptron, MLP, backpropagation, activation functions, and deployment.", [
                ("Backpropagation & Activations", "Chain rule propagates output loss gradients backwards updating layer weights. ReLU mitigates vanishing gradients.", ["ReLU/Softmax", "Dropout", "BatchNorm"]),
            ]),
        ],
    },
]

AUTONOMOUS_SUBJECTS = [
    {
        "code": "24CS401",
        "title": "Modern Data Structures & Competitive Coding",
        "semester": 4,
        "credits": 4.0,
        "subject_type": "Core + Lab",
        "description": "Autonomous industry-aligned syllabus integrating classical data structures with Trie, Segment Tree, Fenwick Tree, and LeetCode-style problem patterns.",
        "objectives": ["Master advanced indexing structures for competitive and systems programming."],
        "outcomes": ["CO1: Solve range-query problems with Segment and Fenwick trees in O(log n)."],
        "textbooks": ["Antti Laaksonen, Competitive Programmer's Handbook."],
        "units": [
            ("Advanced Trees & Tries", 9, "Trie prefix trees, Segment Trees, and Fenwick Binary Indexed Trees.", [
                ("Trie (Prefix Tree)", "Efficient autocomplete and spell-check dictionary supporting O(L) insert and prefix search.", ["Node children map", "Autocomplete", "Word break"]),
                ("Segment Trees for Range Queries", "Supports range sum/min/max queries and point updates both in O(log n) time.", ["Lazy propagation", "4n array size", "RMQ"]),
            ]),
            ("Disjoint Sets & Shortest Paths", 9, "Path compression, union by rank, 0-1 BFS, and Bellman-Ford.", [
                ("DSU with Path Compression", "Near-constant O(alpha(n)) amortized connectivity checks powering Kruskal MST and dynamic graphs.", ["Rank heuristic", "Inverse Ackermann", "Components"]),
            ]),
        ],
    },
    {
        "code": "24CS501",
        "title": "Applied Machine Learning & Generative AI",
        "semester": 5,
        "credits": 4.0,
        "subject_type": "Core + Project",
        "description": "Autonomous elective covering tabular ML, Transformers, RAG pipelines, LLM evaluation, and responsible AI deployment.",
        "objectives": ["Build grounded Retrieval-Augmented Generation applications with evaluation harnesses."],
        "outcomes": ["CO1: Design end-to-end RAG chatbots with vector embeddings and citation checks."],
        "textbooks": ["Chip Huyen, AI Engineering, O'Reilly."],
        "units": [
            ("Transformers & Prompt Engineering", 9, "Self-attention, embeddings, tokenizers, and structured prompting.", [
                ("Self-Attention Mechanism", "Computes weighted relationships between all tokens in parallel using Query, Key, and Value projections.", ["Scaled dot-product", "Multi-head", "Positional encoding"]),
                ("Retrieval-Augmented Generation (RAG)", "Combines dense vector retrieval with LLMs to ground answers in verified documents and reduce hallucinations.", ["Chunking", "Cosine similarity", "Citations"]),
            ]),
        ],
    },
]


def seed_database(db: Session):
    """Idempotently populate demo systems, regulations, departments, users, CSE subjects, and analytics."""
    if db.query(AcademicSystem).count() > 0:
        return

    # 1. Academic Systems
    anna = AcademicSystem(
        code="anna_university",
        name="Anna University Affiliated",
        description="Official affiliated engineering college curriculum governed by Anna University Chennai regulations (R2021, R2017).",
        university_body="Anna University, Chennai",
        is_autonomous=False,
    )
    auto = AcademicSystem(
        code="autonomous",
        name="Autonomous Colleges",
        description="Institution-specific flexible CBCS & OBE curriculum tailored for autonomous engineering colleges.",
        university_body="Autonomous Academic Council",
        is_autonomous=True,
    )
    db.add_all([anna, auto])
    db.flush()

    # 2. Regulations
    r2021 = Regulation(
        system_id=anna.id,
        code="R2021",
        name="Anna University Regulation 2021",
        academic_year="2021-2025",
        college_name="Anna University Affiliated Colleges",
        grading_system="CBCS 10-Point Grade Scale",
        description="Outcome-based curriculum introduced in 2021 for B.E./B.Tech programs.",
    )
    r2017 = Regulation(
        system_id=anna.id,
        code="R2017",
        name="Anna University Regulation 2017",
        academic_year="2017-2021",
        college_name="Anna University Affiliated Colleges",
        grading_system="CBCS 10-Point Grade Scale",
        description="Legacy reference regulation for previous-year question paper mapping.",
    )
    aut2024 = Regulation(
        system_id=auto.id,
        code="AUT-R2024",
        name="Autonomous Regulation 2024",
        academic_year="2024-2028",
        college_name="Sri Venkateswara College of Engineering (Autonomous)",
        grading_system="Flexible Relative Grading (10-Point)",
        description="Industry-aligned flexible autonomous curriculum featuring GenAI and competitive coding electives.",
    )
    db.add_all([r2021, r2017, aut2024])
    db.flush()

    # 3. Departments
    cse = Department(code="CSE", name="Computer Science and Engineering", hod_name="Dr. Meenakshi Sundaram", description="Core software systems, AI, algorithms, networks, and database engineering.")
    it = Department(code="IT", name="Information Technology", hod_name="Dr. Senthil Nathan", description="Web platforms, enterprise systems, cloud computing, and cybersecurity.")
    ece = Department(code="ECE", name="Electronics and Communication Engineering", hod_name="Dr. Priya Dharshini", description="Embedded systems, VLSI, signal processing, and wireless communication.")
    aids = Department(code="AIDS", name="Artificial Intelligence and Data Science", hod_name="Dr. Aravind Balaji", description="Statistical learning, deep learning, NLP, and big data analytics.")
    db.add_all([cse, it, ece, aids])
    db.flush()

    # 4. Users (Admin, Faculty, Students)
    admin = User(
        email="admin@college.edu",
        full_name="stephan strange",
        password_hash=hash_password("admin@123"),
        role="admin",
        roll_number="ADM-001",
        department_id=cse.id,
        regulation_id=r2021.id,
        semester=4,
        college_name="Sri Venkateswara College of Engineering",
        theme_pref="light",
    )
    admin2 = User(
        email="veeran@college.edu",
        full_name="veeran",
        password_hash=hash_password("veeran@123"),
        role="admin",
        roll_number="ADM-002",
        department_id=cse.id,
        regulation_id=r2021.id,
        semester=4,
        college_name="Sri Venkateswara College of Engineering",
        theme_pref="light",
    )
    faculty = User(
        email="faculty@college.edu",
        full_name="Stephan",
        password_hash=hash_password("faculty@123"),
        role="faculty",
        roll_number="FAC-CSE-101",
        department_id=cse.id,
        regulation_id=r2021.id,
        semester=4,
        college_name="Sri Venkateswara College of Engineering",
        theme_pref="academic",
    )
    faculty2 = User(
        email="sam@college.edu",
        full_name="Sam",
        password_hash=hash_password("sam@123"),
        role="faculty",
        roll_number="FAC-CSE-102",
        department_id=cse.id,
        regulation_id=aut2024.id,
        semester=5,
        college_name="Sri Venkateswara College of Engineering",
    )
    student = User(
        email="student@college.edu",
        full_name="Tagore Santhosh S.A",
        password_hash=hash_password("student@123"),
        role="student",
        roll_number="312222104001",
        department_id=cse.id,
        regulation_id=r2021.id,
        semester=4,
        college_name="Sri Venkateswara College of Engineering",
        theme_pref="light",
    )
    extra_students = [
        User(email="dharshan@college.edu", full_name="Dharshan prabu B.V", password_hash=hash_password("dharshan@123"), role="student", roll_number="312222104002", department_id=cse.id, regulation_id=r2021.id, semester=4),
        User(email="surya@college.edu", full_name="Surya . I", password_hash=hash_password("surya@123"), role="student", roll_number="312222104003", department_id=cse.id, regulation_id=r2021.id, semester=4),
        User(email="rupesh@college.edu", full_name="Rupesh", password_hash=hash_password("rupesh@123"), role="student", roll_number="312222104004", department_id=cse.id, regulation_id=r2021.id, semester=4),
        User(email="kavinraj@college.edu", full_name="KavinRaj", password_hash=hash_password("kavinraj@123"), role="student", roll_number="312222104005", department_id=cse.id, regulation_id=r2021.id, semester=5),
        User(email="yogeshwaran@college.edu", full_name="Yogeshwaran", password_hash=hash_password("yogeshwaran@123"), role="student", roll_number="312222104006", department_id=cse.id, regulation_id=aut2024.id, semester=4),
    ]
    db.add_all([admin, admin2, faculty, faculty2, student] + extra_students)
    db.flush()

    # 5. Subjects + Units + Topics
    created_subjects: list[Subject] = []

    def _insert_subject_list(items, regulation_obj, fac_obj):
        for sdata in items:
            subj = Subject(
                code=sdata["code"],
                title=sdata["title"],
                department_id=cse.id,
                regulation_id=regulation_obj.id,
                semester=sdata["semester"],
                credits=sdata["credits"],
                subject_type=sdata["subject_type"],
                description=sdata["description"],
                objectives_json=json.dumps(sdata["objectives"]),
                outcomes_json=json.dumps(sdata["outcomes"]),
                textbooks_json=json.dumps(sdata["textbooks"]),
                faculty_id=fac_obj.id,
                is_published=True,
            )
            db.add(subj)
            db.flush()
            for u_idx, (u_title, u_hrs, u_sum, topics_data) in enumerate(sdata["units"], 1):
                unit = SyllabusUnit(
                    subject_id=subj.id,
                    unit_number=u_idx,
                    title=u_title,
                    hours=u_hrs,
                    summary=u_sum,
                )
                db.add(unit)
                db.flush()
                for t_idx, (t_title, t_ov, t_kps) in enumerate(topics_data):
                    db.add(
                        Topic(
                            unit_id=unit.id,
                            title=t_title,
                            content_overview=t_ov,
                            key_points_json=json.dumps(t_kps),
                            difficulty=["Easy", "Medium", "Medium", "Hard"][t_idx % 4],
                            order_index=t_idx,
                        )
                    )
            db.flush()
            created_subjects.append(subj)

    _insert_subject_list(CSE_SUBJECTS, r2021, faculty)
    _insert_subject_list(AUTONOMOUS_SUBJECTS, aut2024, faculty2)

    # Index official syllabus into RAG DocumentChunk table
    for subj in created_subjects:
        db.refresh(subj)
        index_subject_syllabus(db, subj)

    ds = next(s for s in created_subjects if s.code == "CS3301")
    dbms = next(s for s in created_subjects if s.code == "CS3492")
    os_subj = next(s for s in created_subjects if s.code == "CS3451")
    cn = next(s for s in created_subjects if s.code == "CS3591")
    daa = next(s for s in created_subjects if s.code == "CS3401")
    se = next(s for s in created_subjects if s.code == "CS3551")
    ai = next(s for s in created_subjects if s.code == "CS3491")
    ml = next(s for s in created_subjects if s.code == "CS3493")

    # 6. Sample Study Materials (indexed for RAG!)
    sample_materials = [
        (ds, ds.units[1], "AVL Trees & Rotations Lecture Notes", "notes", "CS3301_Unit2_AVL_Notes.pdf",
         "AVL tree is a self-balancing binary search tree invented by Adelson-Velsky and Landis. Balance factor BF(node) = height(left) - height(right) must always be -1, 0, or +1. Whenever insertion or deletion violates balance, four rotations restore O(log n) height: LL (single right rotation), RR (single left rotation), LR (left then right double rotation), and RL (right then left double rotation). AVL trees are ideal for read-heavy database lookups requiring strict worst-case O(log n) latency."),
        (ds, ds.units[2], "Graph Algorithms PYQ Solved Pack (2021-2024)", "question_paper", "CS3301_Graph_PYQ_2024.pdf",
         "Anna University Nov/Dec 2024 Part B: Explain Dijkstra's shortest path algorithm using a priority queue with a 6-vertex weighted directed graph. Note: Dijkstra fails on negative edge weights; use Bellman-Ford when negative edges exist. Compare Prim's algorithm O(E log V) and Kruskal's algorithm using Disjoint Set Union (DSU) for Minimum Spanning Trees."),
        (dbms, dbms.units[1], "SQL Normalization Cheat Sheet (1NF to BCNF)", "notes", "CS3492_Normalization_Guide.pdf",
         "Normalization removes insertion, update, and deletion anomalies. 1NF enforces atomic single-valued attributes. 2NF removes partial dependencies on composite primary keys. 3NF removes transitive dependencies so every non-prime attribute depends directly on a candidate key. BCNF requires every non-trivial functional dependency X -> Y to have X as a superkey. Example: Student(RegNo, DeptID, DeptName) suffers redundancy and splits into Student(RegNo, DeptID) and Department(DeptID, DeptName)."),
        (dbms, dbms.units[2], "ACID, 2PL & Serializability Reference PPT", "ppt", "CS3492_Unit3_Transactions.pptx",
         "Transactions guarantee Atomicity, Consistency, Isolation, and Durability. Strict Two-Phase Locking holds all exclusive locks until commit or abort preventing cascading aborts. Precedence graphs detect conflict serializability: draw directed edge Ti -> Tj if Ti performs a conflicting Read/Write before Tj. An acyclic graph proves conflict serializability. Wait-for graph cycles indicate deadlocks."),
        (os_subj, os_subj.units[1], "CPU Scheduling Numericals & Formulas", "notes", "CS3451_Scheduling_Numericals.pdf",
         "Turnaround Time (TAT) = Completion Time - Arrival Time. Waiting Time (WT) = Turnaround Time - Burst Time. Response Time = First CPU Allocation - Arrival Time. FCFS exhibits the convoy effect when a long CPU burst blocks short processes. Preemptive SRTF yields minimum average waiting time. Round Robin fairness depends directly on time quantum q: very small q increases context switching overhead, very large q degrades into FCFS."),
        (os_subj, os_subj.units[3], "Virtual Memory & Page Replacement Lab Guide", "reference_book", "CS3451_Paging_LRU_Guide.pdf",
         "Virtual memory lets programs execute larger than physical RAM using demand paging. Effective Access Time EAT = (1 - p) * ma + p * page_fault_time. FIFO suffers Belady's anomaly where increasing frames increases faults. LRU replaces the page unused for the longest duration and never exhibits Belady's anomaly. Optimal (Belady) gives the theoretical minimum fault count as a benchmark."),
        (cn, cn.units[1], "TCP Congestion Control & 3-Way Handshake Slides", "ppt", "CS3591_TCP_Congestion.pptx",
         "TCP guarantees reliable ordered delivery using sequence numbers, cumulative acknowledgments, checksums, and sliding windows. Congestion control uses AIMD (Additive Increase Multiplicative Decrease): Slow Start doubles cwnd per RTT until ssthresh, then Congestion Avoidance increments cwnd by 1 MSS per RTT. Triple duplicate ACK triggers Fast Retransmit and Fast Recovery."),
        (daa, daa.units[2], "Dynamic Programming Master Reference Notes", "notes", "CS3401_DP_Reference.pdf",
         "Dynamic Programming solves problems displaying Optimal Substructure and Overlapping Subproblems. 0/1 Knapsack DP recurrence: K[i][w] = max(K[i-1][w], val[i-1] + K[i-1][w-wt[i-1]]) running in O(nW) pseudo-polynomial time. Floyd-Warshall updates D[i][j] = min(D[i][j], D[i][k] + D[k][j]) in O(V^3)."),
        (ai, ai.units[1], "A* Search & Alpha-Beta Pruning Exam Prep", "notes", "CS3491_Unit2_Search.pdf",
         "A* search combines path cost g(n) and heuristic estimate h(n) via f(n) = g(n) + h(n). An admissible heuristic h(n) <= h*(n) guarantees optimal solutions in tree search. Alpha-Beta pruning tracks alpha (best maximizer value) and beta (best minimizer value) and prunes whenever alpha >= beta, preserving the exact Minimax result while visiting far fewer nodes."),
        (ml, ml.units[0], "Bias-Variance & Regularization Reference PDF", "reference_book", "CS3493_Bias_Variance_Guide.pdf",
         "Expected prediction error decomposes into Bias^2 + Variance + Irreducible Noise. L2 Ridge regression adds lambda * sum(w^2) shrinking weights smoothly. L1 Lasso adds lambda * sum(|w|) producing sparse feature selection. Always standardize features before Ridge, Lasso, KNN, SVM, or PCA, and fit scalers strictly on training folds to prevent data leakage."),
    ]
    for subj, unit, title, mtype, fname, text in sample_materials:
        mat = Material(
            subject_id=subj.id,
            unit_id=unit.id if unit else None,
            title=title,
            description=f"Verified faculty study resource mapped to {subj.code} {f'Unit {unit.unit_number}' if unit else ''}.",
            material_type=mtype,
            filename=fname,
            stored_name="",
            mime_type="application/pdf" if fname.endswith(".pdf") else "application/vnd.openxmlformats-officedocument.presentationml.presentation",
            size_bytes=len(text) * 280 + 145000,
            extracted_text=text,
            downloads=12 + (subj.id * 7) % 85,
            uploaded_by=faculty.id,
        )
        db.add(mat)
        db.flush()
        db.refresh(mat)
        index_material(db, mat)

    # 7. Important Questions (2, 13, 16 marks)
    iq_data = [
        (ds, ds.units[1], 2, "Define balance factor in an AVL tree.", "BF = height(left subtree) - height(right subtree), must lie in {-1, 0, +1}.", "Repeated 5x"),
        (ds, ds.units[1], 13, "Explain the four rotations (LL, RR, LR, RL) used to rebalance an AVL tree with neat diagrams and trace insertion of 20, 10, 5, 15, 25.", "Define AVL, show single & double rotation diagrams, trace step-by-step balance checks, state O(log n) complexity.", "High Probability"),
        (ds, ds.units[2], 16, "Compare Dijkstra's shortest path, Prim's MST, and Kruskal's MST algorithms with worked graph examples, pseudocode, and complexity analysis.", "Step-by-step table trace, DSU explanation, edge cases (negative weights).", "Part-C Expected"),
        (dbms, dbms.units[1], 2, "Distinguish between 3NF and BCNF.", "In 3NF right side can be prime attribute; BCNF strictly requires left side X of every non-trivial FD X->Y to be a superkey.", "Repeated 6x"),
        (dbms, dbms.units[1], 13, "Explain 1NF, 2NF, 3NF, and BCNF normalization with a concrete Student-Course-Faculty relation decomposing away all anomalies.", "Unnormalized table, partial & transitive FD removal, lossless join verification.", "High Probability"),
        (dbms, dbms.units[2], 13, "What is Two-Phase Locking (2PL)? Explain Strict 2PL, conflict serializability, and precedence graph testing with an example schedule.", "Growing/shrinking phases, S/X lock compatibility matrix, cycle detection.", "Repeated 4x"),
        (os_subj, os_subj.units[1], 13, "Solve Gantt chart, Average Waiting Time, and Turnaround Time for FCFS, SJF, Priority, and Round Robin (q=3ms) scheduling.", "Include formulas TAT=CT-AT, WT=TAT-BT, discuss convoy effect and aging.", "High Probability"),
        (os_subj, os_subj.units[3], 16, "Explain Demand Paging, TLB Effective Access Time, and compare FIFO, LRU, and Optimal page replacement on a reference string with 3 and 4 frames.", "Discuss Belady's anomaly and thrashing working-set mitigation.", "Part-C Expected"),
        (cn, cn.units[1], 13, "Explain TCP congestion control phases (Slow Start, Congestion Avoidance, Fast Retransmit, Fast Recovery) with cwnd vs RTT graph.", "Include AIMD rule, timeout vs triple-dup ACK behavior.", "High Probability"),
        (ai, ai.units[1], 13, "Explain A* search algorithm and prove how admissibility guarantees optimality. Trace a heuristic graph example.", "f(n)=g(n)+h(n), priority queue trace, compare with Greedy Best-First.", "Repeated 5x"),
        (ml, ml.units[0], 13, "Explain the Bias-Variance tradeoff with a diagram and compare L1 Lasso vs L2 Ridge regularization.", "Error decomposition equation, underfitting vs overfitting remedies.", "High Probability"),
    ]
    for subj, unit, marks, q, outline, tag in iq_data:
        db.add(ImportantQuestion(
            subject_id=subj.id,
            unit_id=unit.id,
            question=q,
            answer_outline=outline,
            marks=marks,
            frequency_tag=tag,
            exam_year="AU Nov/Dec 2024",
            created_by=faculty.id,
        ))

    # 8. Assignments
    today = datetime.now(timezone.utc)
    assignments = [
        (dbms, "ER-to-Relational Schema & BCNF Normalization Case Study", "Design a complete college placement portal schema with ER diagram and normalize every table up to BCNF.", (today + timedelta(days=4)).strftime("%Y-%m-%d"), 20),
        (os_subj, "CPU Scheduling & Banker's Algorithm Lab Report", "Implement FCFS, Round Robin, and Banker's safety check in C/Python and compare waiting times.", (today + timedelta(days=7)).strftime("%Y-%m-%d"), 25),
        (daa, "Dynamic Programming Comparative Analysis", "Solve 0/1 Knapsack and LCS using recursion, memoization, and tabulation; plot execution time.", (today + timedelta(days=10)).strftime("%Y-%m-%d"), 20),
        (ai, "A* Maze Solver & Heuristic Evaluation", "Compare Manhattan vs Euclidean admissible heuristics on a 20x20 grid maze.", (today + timedelta(days=12)).strftime("%Y-%m-%d"), 15),
    ]
    for subj, title, desc, due, marks in assignments:
        db.add(Assignment(subject_id=subj.id, title=title, description=desc, due_date=due, max_marks=marks, created_by=faculty.id))

    # 9. Quizzes + Questions + Sample Attempts
    quizzes_seed = [
        (dbms, dbms.units[1], "DBMS Normalization & SQL Mastery Quiz", "Test 1NF-BCNF concepts, keys, and SQL clauses.", 10, "Medium", [
            ("Which normal form strictly requires that for every non-trivial functional dependency X -> Y, X must be a superkey?", ["1NF", "2NF", "3NF", "BCNF"], 3, "BCNF eliminates all redundancies caused by functional dependencies by requiring X to be a superkey."),
            ("Which SQL clause filters aggregated groups AFTER GROUP BY?", ["WHERE", "HAVING", "ORDER BY", "DISTINCT"], 1, "WHERE filters individual rows before grouping; HAVING filters aggregated groups."),
            ("What does 'A' stand for in ACID transaction properties?", ["Availability", "Atomicity", "Asymmetry", "Aggregation"], 1, "Atomicity guarantees all-or-nothing execution of a transaction."),
            ("Which structure is most widely used in RDBMS for range queries and ordered indexing?", ["Stack", "B+ Tree", "Adjacency Matrix", "Circular Queue"], 1, "B+ trees link all leaf nodes sequentially making range scans extremely fast."),
            ("Which theorem characterizes the trade-off between Consistency, Availability, and Partition Tolerance in NoSQL?", ["Master Theorem", "CAP Theorem", "Cook-Levin Theorem", "Bayes Theorem"], 1, "CAP theorem states a distributed store under network partition must choose C or A."),
        ]),
        (os_subj, os_subj.units[1], "OS Scheduling & Memory Practice Test", "Quick check on CPU scheduling, deadlocks, and paging.", 10, "Medium", [
            ("Which scheduling algorithm is known to cause the convoy effect?", ["Round Robin", "FCFS", "SRTF", "Multilevel Queue"], 1, "In FCFS, one long CPU-bound process holds up many shorter processes behind it."),
            ("Which page replacement algorithm can suffer from Belady's Anomaly?", ["LRU", "Optimal", "FIFO", "Clock-LRU"], 2, "FIFO can paradoxically produce more page faults when allocated additional frames."),
            ("Which algorithm checks safe sequences to avoid deadlocks?", ["Dijkstra's Algorithm", "Banker's Algorithm", "Kruskal's Algorithm", "Belady's Algorithm"], 1, "Banker's Algorithm ensures resource allocation leaves the system in a safe state."),
            ("What hardware cache accelerates virtual-to-physical address translation?", ["L2 Data Cache", "TLB", "MMU Register", "Page Swap Area"], 1, "The Translation Lookaside Buffer (TLB) caches recent page table entries."),
            ("Turnaround Time is calculated as:", ["Burst Time - Arrival Time", "Completion Time - Arrival Time", "Waiting Time - Burst Time", "Arrival Time + Response Time"], 1, "TAT measures total elapsed time from process arrival to completion."),
        ]),
        (ds, ds.units[1], "Data Structures: Trees & Graphs Check", "Verify BST, AVL rotations, heaps, and traversal basics.", 8, "Easy", [
            ("What is the worst-case time complexity of searching in a balanced AVL tree?", ["O(1)", "O(log n)", "O(n)", "O(n log n)"], 1, "AVL trees keep height O(log n), guaranteeing logarithmic search."),
            ("Which traversal of a Binary Search Tree produces keys in sorted ascending order?", ["Preorder", "Postorder", "Inorder", "Level Order"], 2, "Inorder visits Left, Root, Right — yielding sorted keys for BSTs."),
            ("Which data structure is used internally by Breadth-First Search (BFS)?", ["Stack", "Queue", "Min-Heap", "Hash Table"], 1, "BFS explores vertices level-by-level using a FIFO queue."),
            ("Which algorithm finds shortest paths in graphs with non-negative weights?", ["Dijkstra's Algorithm", "Prim's Algorithm", "Kruskal's Algorithm", "DFS"], 0, "Dijkstra's greedy relaxation computes single-source shortest paths for non-negative edges."),
            ("What is the time complexity of linear probing hash lookup on average (good load factor)?", ["O(1)", "O(log n)", "O(n)", "O(n^2)"], 0, "With low load factor and uniform hashing, lookups take O(1) expected time."),
        ]),
    ]
    created_quizzes = []
    for subj, unit, title, desc, tlim, diff, qs in quizzes_seed:
        qz = Quiz(
            subject_id=subj.id,
            unit_id=unit.id,
            title=title,
            description=desc,
            time_limit_min=tlim,
            total_marks=len(qs),
            difficulty=diff,
            created_by=faculty.id,
        )
        db.add(qz)
        db.flush()
        for qt, opts, ci, exp in qs:
            db.add(QuizQuestion(quiz_id=qz.id, question=qt, options_json=json.dumps(opts), correct_index=ci, explanation=exp, marks=1))
        created_quizzes.append(qz)

    db.flush()
    # Past quiz attempts for realistic dashboard charts
    attempt_scores = [
        (created_quizzes[0], student.id, 4, 5, 80.0, 5),
        (created_quizzes[1], student.id, 3, 5, 60.0, 3),
        (created_quizzes[2], student.id, 5, 5, 100.0, 1),
        (created_quizzes[0], extra_students[0].id, 5, 5, 100.0, 2),
        (created_quizzes[1], extra_students[0].id, 4, 5, 80.0, 2),
        (created_quizzes[2], extra_students[1].id, 4, 5, 80.0, 4),
    ]
    for qz, sid, sc, tm, pct, days_ago in attempt_scores:
        db.add(QuizAttempt(
            quiz_id=qz.id,
            student_id=sid,
            score=sc,
            total_marks=tm,
            percentage=pct,
            completed_at=today - timedelta(days=days_ago),
        ))

    # 10. Flashcards
    flashcards_seed = [
        (ds, ds.units[1], "What is the allowed balance factor in an AVL tree?", "-1, 0, or +1 (computed as height of left subtree minus height of right subtree).", "Easy"),
        (dbms, dbms.units[1], "What does BCNF stand for and state its rule?", "Boyce-Codd Normal Form: For every non-trivial FD X -> Y, X must be a superkey.", "Medium"),
        (os_subj, os_subj.units[2], "List the 4 Coffman conditions for deadlock.", "1. Mutual Exclusion  2. Hold and Wait  3. No Preemption  4. Circular Wait.", "Easy"),
        (cn, cn.units[1], "State the TCP 3-Way Handshake packets.", "Client -> Server: SYN  |  Server -> Client: SYN-ACK  |  Client -> Server: ACK.", "Easy"),
        (ai, ai.units[1], "What makes a heuristic h(n) admissible in A*?", "It never overestimates the actual minimum cost h*(n) to reach the goal: 0 <= h(n) <= h*(n).", "Medium"),
        (ml, ml.units[0], "Difference between L1 (Lasso) and L2 (Ridge) regularization?", "L1 drives less useful weights exactly to 0 (feature selection); L2 shrinks weights smoothly toward 0.", "Medium"),
    ]
    for subj, unit, front, back, diff in flashcards_seed:
        db.add(Flashcard(subject_id=subj.id, unit_id=unit.id, front=front, back=back, difficulty=diff, created_by=faculty.id))

    # 11. Realistic Student Progress (Arjun completed ~48% across Sem 4 subjects!)
    for subj in [dbms, os_subj, daa, ai, ds]:
        all_topics = [t for u in subj.units for t in u.topics]
        complete_count = max(2, int(len(all_topics) * (0.7 if subj.code == "CS3301" else 0.45 if subj.code in ("CS3492", "CS3451") else 0.3)))
        for t in all_topics[:complete_count]:
            db.add(StudentTopicProgress(
                student_id=student.id,
                subject_id=subj.id,
                unit_id=t.unit_id,
                topic_id=t.id,
                is_completed=True,
                updated_at=today - timedelta(hours=t.id * 3),
            ))

    # 12. Sample Chat Session
    sample_session = ChatSession(
        user_id=student.id,
        subject_id=dbms.id,
        unit_id=dbms.units[1].id,
        title="BCNF vs 3NF Exam Prep",
        mode="13_mark",
        created_at=today - timedelta(days=1),
        updated_at=today - timedelta(days=1),
    )
    db.add(sample_session)
    db.flush()
    db.add(ChatMessage(
        session_id=sample_session.id,
        role="user",
        content="Explain BCNF vs 3NF with an example for 13 marks",
        mode="13_mark",
    ))
    db.add(ChatMessage(
        session_id=sample_session.id,
        role="assistant",
        content=(
            "### 13-Mark Answer (Anna University Part-B Format)\n\n"
            "**3NF** removes transitive dependencies while allowing right-hand side attributes to be prime attributes. "
            "**BCNF** is a stricter form requiring every determinant `X` in a non-trivial functional dependency `X → Y` to be a superkey.\n\n"
            "- **3NF** always guarantees *both* lossless join and dependency preservation.\n"
            "- **BCNF** guarantees lossless join and zero FD redundancy, though occasionally a dependency may not be preserved.\n\n"
            "*Source: [SQL Normalization Cheat Sheet (1NF to BCNF), Unit 2]*"
        ),
        mode="13_mark",
        citations_json=json.dumps([{"source_title": "SQL Normalization Cheat Sheet (1NF to BCNF)", "source_type": "notes", "unit_label": "Unit 2", "score": 0.91}]),
        grounded=True,
        ai_engine="local_rag",
    ))

    # 13. Activity Logs
    activities = [
        (student.id, "quiz_completed", "Scored 100% on Data Structures: Trees & Graphs Check", ds.id, 1),
        (student.id, "ai_chat", "Asked AI Chatbot: BCNF vs 3NF (13-Mark Mode)", dbms.id, 2),
        (student.id, "topic_completed", "Completed AVL Trees & Rotations (Unit 2)", ds.id, 4),
        (student.id, "material_viewed", "Downloaded CPU Scheduling Numericals & Formulas", os_subj.id, 6),
        (faculty.id, "material_uploaded", "Uploaded A* Search & Alpha-Beta Pruning Exam Prep", ai.id, 12),
        (admin.id, "regulation_updated", "Published Autonomous Regulation 2024 (AUT-R2024)", None, 24),
    ]
    for uid, action, details, sid, hrs in activities:
        db.add(ActivityLog(user_id=uid, action=action, details=details, subject_id=sid, created_at=today - timedelta(hours=hrs)))

    db.commit()
