"""Seed curriculum subjects, topics, questions, and verified learning resources."""

from pathlib import Path
from typing import Dict, List, Optional, Tuple

from database.db import db_session

SUBJECTS = [
    {
        "name": "Mathematics",
        "code": "MATH",
        "description": "Core mathematical foundations from linear equations and algebra to calculus.",
        "icon": "Calculate",
        "category": "Mathematics",
        "estimated_hours": 18,
        "tags": "Algebra,Calculus,Equations",
    },
    {
        "name": "Python Programming",
        "code": "PYTH",
        "description": "Structured programming, recursion, functions, and object-oriented Python design.",
        "icon": "Code",
        "category": "Computer Science",
        "estimated_hours": 15,
        "tags": "Python,OOP,Recursion",
    },
    {
        "name": "Data Structures & Algorithms",
        "code": "DSA",
        "description": "Asymptotic complexity, linear structures, trees, graphs, and dynamic programming.",
        "icon": "AccountTree",
        "category": "Computer Science",
        "estimated_hours": 22,
        "tags": "Algorithms,Trees,DP",
    },
    {
        "name": "Machine Learning Fundamentals",
        "code": "AIML",
        "description": "Probability, supervised learning algorithms, and rigorous model evaluation.",
        "icon": "Psychology",
        "category": "Data Science",
        "estimated_hours": 20,
        "tags": "ML,Random Forest,BKT",
    },
]

# Each topic tuple: (subject_code, name, description, prerequisite_name_or_None, order_index, p_init, p_transit, p_guess, p_slip)
TOPICS: List[Tuple[str, str, str, Optional[str], int, float, float, float, float]] = [
    # Mathematics
    (
        "MATH",
        "Arithmetic & Linear Equations",
        "Ratios, percentages, order of operations, and solving single-variable linear equations.",
        None,
        1,
        0.35,
        0.25,
        0.25,
        0.08,
    ),
    (
        "MATH",
        "Algebra",
        "Polynomials, factoring, quadratic equations, systems of equations, and inequalities.",
        "Arithmetic & Linear Equations",
        2,
        0.25,
        0.20,
        0.25,
        0.10,
    ),
    (
        "MATH",
        "Calculus Foundations",
        "Limits, derivatives, optimization, and basic definite/indefinite integrals.",
        "Algebra",
        3,
        0.20,
        0.18,
        0.25,
        0.12,
    ),
    # Python Programming
    (
        "PYTH",
        "Python Basics & Control Flow",
        "Data types, conditionals, loops, lists, dictionaries, and comprehensions.",
        None,
        1,
        0.35,
        0.25,
        0.25,
        0.08,
    ),
    (
        "PYTH",
        "Functions & Recursion",
        "Scope, *args/**kwargs, lambda expressions, recursion, and memoization.",
        "Python Basics & Control Flow",
        2,
        0.25,
        0.20,
        0.25,
        0.10,
    ),
    (
        "PYTH",
        "Object-Oriented Programming",
        "Classes, inheritance, polymorphism, encapsulation, and special methods.",
        "Functions & Recursion",
        3,
        0.20,
        0.18,
        0.25,
        0.10,
    ),
    # Data Structures & Algorithms
    (
        "DSA",
        "Arrays & Complexity Analysis",
        "Big-O notation, arrays, stacks, queues, hashing, and two-pointer techniques.",
        None,
        1,
        0.30,
        0.22,
        0.25,
        0.10,
    ),
    (
        "DSA",
        "Trees & Graphs",
        "Binary search trees, BFS, DFS, shortest paths, and topological sorting.",
        "Arrays & Complexity Analysis",
        2,
        0.22,
        0.18,
        0.25,
        0.12,
    ),
    (
        "DSA",
        "Dynamic Programming",
        "Optimal substructure, overlapping subproblems, knapsack, and sequence DP.",
        "Trees & Graphs",
        3,
        0.18,
        0.16,
        0.25,
        0.12,
    ),
    # Machine Learning Fundamentals
    (
        "AIML",
        "Probability & Statistics",
        "Conditional probability, Bayes' theorem, expectation, variance, and distributions.",
        None,
        1,
        0.30,
        0.22,
        0.25,
        0.10,
    ),
    (
        "AIML",
        "Supervised Learning",
        "Linear/logistic regression, decision trees, random forests, and regularization.",
        "Probability & Statistics",
        2,
        0.22,
        0.20,
        0.25,
        0.10,
    ),
    (
        "AIML",
        "Model Evaluation & Generalization",
        "Bias-variance tradeoff, cross-validation, ROC-AUC, precision-recall, and leakage.",
        "Supervised Learning",
        3,
        0.20,
        0.18,
        0.25,
        0.10,
    ),
]


# Format: (topic_name, difficulty, question_text, opt_a, opt_b, opt_c, opt_d, correct, explanation, est_sec)
QUESTIONS: List[Tuple[str, str, str, str, str, str, str, str, str, int]] = [
    # --- MATH: Arithmetic & Linear Equations ---
    ("Arithmetic & Linear Equations", "beginner", "Solve for x: 3x + 7 = 22", "x = 3", "x = 5", "x = 7", "x = 15", "B", "Subtract 7 from both sides: 3x = 15, then divide by 3 to get x = 5.", 35),
    ("Arithmetic & Linear Equations", "beginner", "What is 25% of 160?", "32", "40", "45", "64", "B", "25% equals 1/4, and 160 / 4 = 40.", 30),
    ("Arithmetic & Linear Equations", "beginner", "Evaluate: 8 + 2 * (6 - 3)", "14", "30", "18", "11", "A", "By order of operations (PEMDAS), parentheses first: 6 - 3 = 3; multiply: 2 * 3 = 6; add: 8 + 6 = 14.", 30),
    ("Arithmetic & Linear Equations", "intermediate", "Solve for x: 4(x - 2) = 2x + 10", "x = 6", "x = 7", "x = 9", "x = 1", "C", "Expand left side: 4x - 8 = 2x + 10. Subtract 2x and add 8: 2x = 18, so x = 9.", 45),
    ("Arithmetic & Linear Equations", "intermediate", "A jacket priced at $80 is discounted by 15%. What is the sale price?", "$65", "$68", "$70", "$72", "B", "15% of $80 is 0.15 * 80 = $12. Subtracting $12 from $80 gives $68.", 45),
    ("Arithmetic & Linear Equations", "intermediate", "If the ratio of boys to girls in a class is 3:5 and there are 24 boys, how many total students are in the class?", "40", "56", "64", "48", "C", "Each ratio unit represents 24 / 3 = 8 students. Total units = 3 + 5 = 8, so 8 * 8 = 64 students.", 50),
    ("Arithmetic & Linear Equations", "advanced", "Solve for x: (2x + 1)/3 + (x + 4)/4 = 5", "x = 2", "x = 4", "x = 6", "x = 8", "B", "Multiply through by 12: 4(2x + 1) + 3(x + 4) = 60 -> 11x + 16 = 60 -> 11x = 44, so x = 4.", 60),
    ("Arithmetic & Linear Equations", "advanced", "Two trains start 300 km apart and travel toward each other at 70 km/h and 80 km/h. After how many hours do they meet?", "1.5 hours", "2.0 hours", "2.5 hours", "3.0 hours", "B", "Combined closing speed is 70 + 80 = 150 km/h. Time = 300 / 150 = 2.0 hours.", 55),
    ("Arithmetic & Linear Equations", "advanced", "If 3/5 of a number exceeds 2/7 of the same number by 22, what is the number?", "55", "70", "85", "105", "B", "(3/5 - 2/7)x = (21 - 10)/35 x = (11/35)x = 22. Thus x = 22 * 35 / 11 = 70.", 65),

    # --- MATH: Algebra ---
    ("Algebra", "beginner", "Factor completely: x^2 - 9", "(x - 3)(x - 3)", "(x + 3)(x - 3)", "(x + 9)(x - 1)", "x(x - 9)", "B", "x^2 - 9 is a difference of squares: a^2 - b^2 = (a + b)(a - b) = (x + 3)(x - 3).", 35),
    ("Algebra", "beginner", "Simplify: (3x^2 + 4x) + (2x^2 - x + 5)", "5x^2 + 3x + 5", "5x^2 + 5x + 5", "6x^2 + 3x + 5", "5x^2 + 3x - 5", "A", "Combine like terms: (3 + 2)x^2 + (4 - 1)x + 5 = 5x^2 + 3x + 5.", 35),
    ("Algebra", "beginner", "What is the slope of the line y = -4x + 7?", "7", "-4", "4", "-7/4", "B", "In slope-intercept form y = mx + b, the slope m is the coefficient of x, which is -4.", 30),
    ("Algebra", "intermediate", "Find the roots of x^2 - 5x + 6 = 0", "x = -2, -3", "x = 2, 3", "x = 1, 6", "x = -1, 6", "B", "Factoring gives (x - 2)(x - 3) = 0, so the roots are x = 2 and x = 3.", 45),
    ("Algebra", "intermediate", "Solve the system: x + y = 10 and x - y = 4", "x = 6, y = 4", "x = 7, y = 3", "x = 8, y = 2", "x = 5, y = 5", "B", "Adding both equations gives 2x = 14 -> x = 7, and substituting back gives y = 3.", 45),
    ("Algebra", "intermediate", "Which inequality represents the solution to 5 - 2x <= 11?", "x <= -3", "x >= -3", "x <= 3", "x >= 8", "B", "Subtract 5: -2x <= 6. Dividing by -2 reverses the inequality sign: x >= -3.", 50),
    ("Algebra", "advanced", "For what values of k does the quadratic equation x^2 + kx + 9 = 0 have exactly one real root?", "k = 3 or -3", "k = 6 or -6", "k = 9 or -9", "k = 0 only", "B", "A quadratic has one repeated real root when the discriminant b^2 - 4ac = 0: k^2 - 4(1)(9) = 0 -> k^2 = 36 -> k = ±6.", 60),
    ("Algebra", "advanced", "If f(x) = 2x + 3 and g(x) = x^2 - 1, what is f(g(3))?", "15", "19", "80", "21", "B", "First compute g(3) = 3^2 - 1 = 8. Then f(8) = 2(8) + 3 = 19.", 55),
    ("Algebra", "advanced", "What is the sum of the roots of 2x^2 - 10x + 7 = 0?", "5", "-5", "7/2", "10", "A", "By Vieta's formulas for ax^2 + bx + c = 0, the sum of roots is -b/a = -(-10)/2 = 5.", 50),

    # --- MATH: Calculus Foundations ---
    ("Calculus Foundations", "beginner", "What is the derivative of f(x) = x^3?", "3x", "3x^2", "x^2", "3x^3", "B", "Using the power rule d/dx(x^n) = n*x^(n-1), d/dx(x^3) = 3x^2.", 30),
    ("Calculus Foundations", "beginner", "Evaluate the limit: lim_{x->2} (3x + 4)", "6", "8", "10", "12", "C", "Since 3x + 4 is continuous everywhere, substitute x = 2 directly: 3(2) + 4 = 10.", 30),
    ("Calculus Foundations", "beginner", "What is the derivative of a constant f(x) = 42?", "42", "1", "0", "42x", "C", "A constant function has zero rate of change everywhere, so its derivative is 0.", 25),
    ("Calculus Foundations", "intermediate", "Find the derivative of f(x) = (2x + 1)^4", "4(2x + 1)^3", "8(2x + 1)^3", "2(2x + 1)^3", "8(2x + 1)^4", "B", "By the chain rule, multiply the outer derivative 4(2x + 1)^3 by the inner derivative 2 to get 8(2x + 1)^3.", 50),
    ("Calculus Foundations", "intermediate", "Evaluate the definite integral: integral from 0 to 3 of 2x dx", "3", "6", "9", "18", "C", "An antiderivative of 2x is x^2. Evaluating from 0 to 3 gives 3^2 - 0^2 = 9.", 50),
    ("Calculus Foundations", "intermediate", "At what x-value does f(x) = x^2 - 6x + 11 attain its minimum?", "x = -3", "x = 3", "x = 6", "x = 2", "B", "Set f'(x) = 2x - 6 = 0 -> x = 3. Since f''(x) = 2 > 0, x = 3 is a global minimum.", 45),
    ("Calculus Foundations", "advanced", "Evaluate lim_{x->0} (sin(5x) / x)", "0", "1", "5", "1/5", "C", "Rewrite as 5 * (sin(5x)/(5x)). As x -> 0, sin(u)/u -> 1, so the limit is 5.", 55),
    ("Calculus Foundations", "advanced", "Using the product rule, find d/dx [x * e^x]", "e^x", "x * e^x", "(x + 1) * e^x", "(x - 1) * e^x", "C", "Product rule: (x)' e^x + x (e^x)' = 1*e^x + x*e^x = (x + 1)e^x.", 50),
    ("Calculus Foundations", "advanced", "What is the area bounded by y = x^2 and the x-axis from x = 0 to x = 2?", "4/3", "8/3", "4", "8", "B", "Integrate x^2 from 0 to 2: [x^3 / 3]_0^2 = 8/3.", 55),

    # --- PYTHON: Python Basics & Control Flow ---
    ("Python Basics & Control Flow", "beginner", "What is the output of print(type([1, 2, 3])) in Python?", "<class 'tuple'>", "<class 'list'>", "<class 'dict'>", "<class 'set'>", "B", "Square brackets [] create a list object, so type([1, 2, 3]) is <class 'list'>.", 30),
    ("Python Basics & Control Flow", "beginner", "Which keyword is used to exit a loop immediately in Python?", "continue", "pass", "break", "return", "C", "The break statement terminates the innermost enclosing loop immediately.", 30),
    ("Python Basics & Control Flow", "beginner", "What does len({'a': 1, 'b': 2, 'c': 3}) return?", "2", "3", "6", "Error", "B", "len() on a dictionary returns the number of key-value pairs, which is 3.", 30),
    ("Python Basics & Control Flow", "intermediate", "What is the output of [x * 2 for x in range(4) if x % 2 == 1]?", "[0, 2, 4, 6]", "[2, 6]", "[1, 3]", "[2, 4]", "B", "range(4) yields 0, 1, 2, 3. Filtering x % 2 == 1 keeps 1 and 3; multiplying by 2 yields [2, 6].", 45),
    ("Python Basics & Control Flow", "intermediate", "What is the difference between a list and a tuple in Python?", "Lists store only numbers, tuples store strings", "Lists are mutable; tuples are immutable", "Tuples are always faster to sort in-place", "Lists cannot be nested", "B", "Lists can be modified after creation (mutable), whereas tuples cannot have elements reassigned or appended (immutable).", 40),
    ("Python Basics & Control Flow", "intermediate", "What does 'python'[1:4] evaluate to?", "'pyt'", "'yth'", "'ytho'", "'tho'", "B", "String slicing [1:4] starts at index 1 ('y') up to index 4 (exclusive, 'o'), returning 'yth'.", 40),
    ("Python Basics & Control Flow", "advanced", "What happens when modifying a list while iterating directly over it with 'for item in lst:'?", "Python automatically makes a copy", "It raises a RuntimeError always", "Indices shift and elements may be skipped unexpectedly", "It converts the list into a generator", "C", "Mutating a list in place during forward iteration shifts element positions, causing skipped items or logic bugs.", 55),
    ("Python Basics & Control Flow", "advanced", "What is the output of: a = [1, 2]; b = a; b.append(3); print(a)", "[1, 2]", "[1, 2, 3]", "[3]", "TypeError", "B", "b = a aliases the same list object in memory, so mutating via b mutates a as well.", 45),
    ("Python Basics & Control Flow", "advanced", "Which data structure provides O(1) average-case membership testing (`x in container`)?", "list", "tuple", "set", "str", "C", "Python sets use hash tables, giving O(1) average-case lookup for membership checks.", 45),

    # --- PYTHON: Functions & Recursion ---
    ("Functions & Recursion", "beginner", "Which keyword defines a function in Python?", "func", "function", "def", "lambda", "C", "Standard named functions in Python are defined using the def keyword.", 25),
    ("Functions & Recursion", "beginner", "What does a Python function return if it has no return statement?", "0", "False", "None", "Empty string", "C", "A Python function without an explicit return value implicitly returns None.", 30),
    ("Functions & Recursion", "beginner", "What is a base case in a recursive function?", "The largest input possible", "The condition that stops further recursive calls", "A loop inside the function", "The return type annotation", "B", "Every valid recursive function requires a base case to terminate recursion and prevent infinite calls.", 35),
    ("Functions & Recursion", "intermediate", "What does `*args` allow a Python function to accept?", "Only keyword arguments", "A variable number of positional arguments as a tuple", "A variable number of keyword arguments as a dict", "Exactly two arguments", "B", "*args collects any extra positional arguments passed to the function into a tuple.", 40),
    ("Functions & Recursion", "intermediate", "What is the output of: f = lambda x, y=2: x ** y; print(f(3))", "6", "8", "9", "TypeError", "C", "x is 3 and default y is 2, so 3 ** 2 = 9.", 40),
    ("Functions & Recursion", "intermediate", "Why can naive recursive Fibonacci (`fib(n-1) + fib(n-2)`) be slow?", "Python forbids recursion above 10", "It recomputes the same overlapping subproblems exponentially many times", "It allocates too many tuples", "It uses floating-point arithmetic", "B", "Naive recursion has O(2^n) time complexity due to redundant recalculations; memoization reduces it to O(n).", 45),
    ("Functions & Recursion", "advanced", "Why is using a mutable default argument like `def add_item(x, lst=[]):` considered an anti-pattern?", "SyntaxError in Python 3", "The default list is created once at function definition and shared across calls", "Default lists are immutable", "It slows down garbage collection", "B", "Default argument expressions are evaluated once when def runs, so mutations persist across subsequent calls.", 55),
    ("Functions & Recursion", "advanced", "What does `@functools.lru_cache` do when applied to a pure recursive function?", "Converts recursion to multithreading", "Caches function results by arguments to avoid redundant calls", "Increases Python's recursion limit", "Compiles the function to C", "B", "lru_cache memoizes return values keyed by arguments, turning exponential overlapping recursion into linear time.", 50),
    ("Functions & Recursion", "advanced", "What is the output of a closure that captures a loop variable without binding it as a default arg: `funcs = [lambda: i for i in range(3)]; print([f() for f in funcs])`?", "[0, 1, 2]", "[2, 2, 2]", "[0, 0, 0]", "NameError", "B", "Due to late binding in Python closures, all lambdas look up i after the loop ends, when i == 2.", 60),

    # --- PYTHON: Object-Oriented Programming ---
    ("Object-Oriented Programming", "beginner", "What is the first parameter of an instance method in a Python class by convention?", "this", "cls", "self", "obj", "C", "By convention, Python instance methods accept `self` as the first parameter referencing the instance.", 25),
    ("Object-Oriented Programming", "beginner", "Which special method initializes a newly created object's attributes?", "__str__", "__init__", "__new__", "__repr__", "B", "__init__ is the initializer invoked automatically after a new instance is created.", 30),
    ("Object-Oriented Programming", "beginner", "What is inheritance in OOP?", "Deleting unused objects", "A mechanism where a child class acquires attributes and methods from a parent class", "Encrypting class variables", "Running two methods simultaneously", "B", "Inheritance allows a subclass to reuse and extend behavior defined in a base/parent class.", 35),
    ("Object-Oriented Programming", "intermediate", "What does `super().__init__()` do inside a subclass?", "Deletes the parent class", "Calls the parent class's __init__ method", "Creates a static method", "Makes attributes private", "B", "super() delegates method resolution to the parent/next class in the MRO, ensuring parent initialization runs.", 45),
    ("Object-Oriented Programming", "intermediate", "What is the difference between `@classmethod` and `@staticmethod`?", "classmethod receives `cls` as first arg; staticmethod receives no implicit class or instance arg", "staticmethod can mutate class state; classmethod cannot", "classmethod cannot be inherited", "They are identical aliases", "A", "@classmethod binds the class (`cls`), whereas @staticmethod behaves like a plain function namespaced inside the class.", 50),
    ("Object-Oriented Programming", "intermediate", "What is polymorphism in Python?", "Writing classes with zero methods", "Different classes implementing a common interface/method name with class-specific behavior", "Storing only integers in a class", "Restricting a class to one instance", "B", "Polymorphism lets different object types respond to the same method call in ways tailored to each type.", 45),
    ("Object-Oriented Programming", "advanced", "What does the `@property` decorator enable in a Python class?", "Creating global constants", "Exposing getter/setter logic while preserving attribute-access syntax", "Skipping __init__", "Automatic SQL serialization", "B", "@property turns a method into a managed attribute with optional setter/deleter validation.", 50),
    ("Object-Oriented Programming", "advanced", "How does Python resolve multiple inheritance method lookup?", "Depth-first left-to-right", "C3 Linearization (Method Resolution Order / MRO)", "Alphabetical class name order", "Random selection", "B", "Python uses C3 linearization (inspectable via `ClassName.mro()`) to guarantee monotonic, consistent method resolution.", 60),
    ("Object-Oriented Programming", "advanced", "What is the purpose of `__slots__` in a Python class?", "To allow unlimited dynamic attributes", "To prevent dynamic __dict__ allocation and reduce per-instance memory overhead", "To enable multiple constructors", "To serialize classes to JSON", "B", "Defining __slots__ reserves fixed attribute storage without per-instance __dict__, reducing memory footprint.", 60),

    # --- DSA: Arrays & Complexity Analysis ---
    ("Arrays & Complexity Analysis", "beginner", "What is the time complexity of accessing an element by index in an array?", "O(1)", "O(log n)", "O(n)", "O(n log n)", "A", "Arrays store elements contiguously in memory, so index lookup computes base + index*size in O(1) time.", 30),
    ("Arrays & Complexity Analysis", "beginner", "Which data structure follows Last-In, First-Out (LIFO) order?", "Queue", "Stack", "Hash Table", "Linked List", "B", "A Stack pushes and pops elements from the same top end, enforcing LIFO order.", 25),
    ("Arrays & Complexity Analysis", "beginner", "What is the worst-case time complexity of linear search on an unsorted array of n elements?", "O(1)", "O(log n)", "O(n)", "O(n^2)", "C", "In the worst case, linear search inspects all n elements, taking O(n) time.", 30),
    ("Arrays & Complexity Analysis", "intermediate", "What is the time complexity of Binary Search on a sorted array of n elements?", "O(1)", "O(log n)", "O(n)", "O(n log n)", "B", "Binary Search halves the search interval at each comparison, giving O(log n) time.", 40),
    ("Arrays & Complexity Analysis", "intermediate", "Which technique finds two numbers in a sorted array summing to a target in O(n) time and O(1) space?", "Brute force nested loops", "Two-pointer technique from both ends", "Depth-first search", "Bubble sort", "B", "Placing left and right pointers at the array ends and moving inward based on the sum runs in O(n) time and O(1) extra space.", 45),
    ("Arrays & Complexity Analysis", "intermediate", "What is the average-case time complexity of inserting into a well-sized hash table?", "O(1)", "O(log n)", "O(n)", "O(n^2)", "A", "With a good hash function and controlled load factor, hash table insertion takes O(1) expected time.", 40),
    ("Arrays & Complexity Analysis", "advanced", "What is the amortized time complexity of appending n elements to a dynamic array (like Python list)?", "O(1) per append", "O(log n) per append", "O(n) per append", "O(n^2) per append", "A", "Geometric capacity doubling causes occasional O(n) copies whose total cost across n appends is O(n), i.e. O(1) amortized per append.", 55),
    ("Arrays & Complexity Analysis", "advanced", "Kadane's algorithm solves which problem in O(n) time?", "Finding shortest path in a graph", "Maximum contiguous subarray sum", "Sorting integers without comparisons", "Lowest common ancestor", "B", "Kadane's algorithm tracks the maximum subarray ending at each index in a single O(n) pass.", 50),
    ("Arrays & Complexity Analysis", "advanced", "What is the time complexity of Merge Sort in all cases (best, average, worst)?", "O(n)", "O(n log n)", "O(n^2)", "O(log n)", "B", "Merge Sort always divides the array in halves (log n levels) and merges in O(n) per level, yielding Theta(n log n).", 45),

    # --- DSA: Trees & Graphs ---
    ("Trees & Graphs", "beginner", "Which tree traversal visits Left subtree, Root, then Right subtree?", "Preorder", "Inorder", "Postorder", "Level-order", "B", "Inorder traversal follows Left -> Root -> Right, producing sorted order on a Binary Search Tree.", 35),
    ("Trees & Graphs", "beginner", "Which data structure is primarily used to implement Breadth-First Search (BFS)?", "Stack", "Queue", "Priority Queue", "Hash Set only", "B", "BFS explores vertices level by level using a FIFO Queue.", 30),
    ("Trees & Graphs", "beginner", "In a tree with V vertices, how many edges does it have?", "V", "V - 1", "V + 1", "2V", "B", "Any connected acyclic graph (a tree) with V vertices has exactly V - 1 edges.", 30),
    ("Trees & Graphs", "intermediate", "What is the average-case search time complexity in a balanced Binary Search Tree of n nodes?", "O(1)", "O(log n)", "O(n)", "O(n log n)", "B", "A balanced BST has height O(log n), so search descends at most O(log n) levels.", 40),
    ("Trees & Graphs", "intermediate", "Dijkstra's algorithm finds shortest paths from a source vertex when all edge weights are:", "Negative", "Non-negative", "Equal to 1 only", "Floating point only", "B", "Dijkstra's greedy relaxation requires non-negative edge weights; negative weights require Bellman-Ford.", 45),
    ("Trees & Graphs", "intermediate", "Topological sorting is defined only for which type of graph?", "Undirected connected graphs", "Directed Acyclic Graphs (DAGs)", "Complete graphs", "Bipartite graphs only", "B", "A linear ordering of dependencies exists if and only if the directed graph contains no cycles (is a DAG).", 45),
    ("Trees & Graphs", "advanced", "What is the time complexity of Dijkstra's algorithm using a binary min-heap on a graph with V vertices and E edges?", "O(V^2)", "O((V + E) log V)", "O(V * E)", "O(V + E)", "B", "Each vertex and edge triggers at most O(log V) heap operations, giving O((V + E) log V) time.", 55),
    ("Trees & Graphs", "advanced", "Which algorithm detects negative-weight cycles in a weighted directed graph?", "Kruskal's algorithm", "Prim's algorithm", "Bellman-Ford algorithm", "Topological sort", "C", "After V-1 relaxations, Bellman-Ford checks one more pass; any further distance improvement indicates a negative cycle.", 55),
    ("Trees & Graphs", "advanced", "Kruskal's Minimum Spanning Tree algorithm efficiently checks for cycles using:", "A stack", "Disjoint Set Union (Union-Find) with path compression", "Binary Search Tree", "Adjacency matrix multiplication", "B", "Union-Find tracks connected components in near-constant amortized time O(alpha(V)) per edge.", 55),

    # --- DSA: Dynamic Programming ---
    ("Dynamic Programming", "beginner", "Which two properties characterize problems solvable by Dynamic Programming?", "Greedy choice and sorting", "Optimal substructure and overlapping subproblems", "Randomization and hashing", "Recursion and binary search", "B", "DP applies when an optimal solution builds from optimal subsolutions (optimal substructure) and subproblems repeat.", 35),
    ("Dynamic Programming", "beginner", "What is the difference between top-down DP and bottom-up DP?", "Top-down uses memoization with recursion; bottom-up uses iterative tabulation", "Bottom-up is always exponential", "Top-down cannot use arrays", "They solve different problems", "A", "Top-down recurses and caches results (memoization), while bottom-up fills a table iteratively from base cases.", 40),
    ("Dynamic Programming", "beginner", "What is the time complexity of computing the nth Fibonacci number using bottom-up DP?", "O(1)", "O(log n)", "O(n)", "O(2^n)", "C", "Bottom-up DP computes F(0) through F(n) sequentially in O(n) time.", 35),
    ("Dynamic Programming", "intermediate", "In the 0/1 Knapsack problem with N items and capacity W, what is the standard DP table time complexity?", "O(N + W)", "O(N * W)", "O(2^N)", "O(N log W)", "B", "The DP table has N * W states (item index by remaining capacity), each computed in O(1) time.", 50),
    ("Dynamic Programming", "intermediate", "What is the time complexity of computing the Longest Common Subsequence (LCS) of strings of lengths m and n?", "O(m + n)", "O(m * n)", "O(m^2 * n^2)", "O(2^(m+n))", "B", "LCS fills an (m+1) x (n+1) DP grid in O(m * n) time.", 50),
    ("Dynamic Programming", "intermediate", "In Coin Change (minimum coins to form amount A using C coin types), how can space be optimized?", "From O(C * A) to O(A) using a 1D DP array", "Space cannot be reduced below O(C * A)", "To O(1) always", "Using a stack of size C", "A", "Unbounded coin transitions only depend on the current 1D array dp[0..A], reducing space to O(A).", 55),
    ("Dynamic Programming", "advanced", "What is the optimal time complexity to find the length of the Longest Increasing Subsequence (LIS) using patience sorting / binary search?", "O(n^2)", "O(n log n)", "O(n)", "O(2^n)", "B", "Maintaining tail elements of increasing subsequences and updating via binary search achieves O(n log n).", 60),
    ("Dynamic Programming", "advanced", "Why does greedy selection fail for the 0/1 Knapsack problem (unlike Fractional Knapsack)?", "Items cannot be split, so picking highest value/weight ratio can leave unusable capacity", "Weights are always negative", "Greedy is slower than DP", "0/1 Knapsack has no optimal substructure", "A", "Because items are indivisible in 0/1 Knapsack, locally greedy picks may block a higher-total combination.", 55),
    ("Dynamic Programming", "advanced", "How many states are used in bitmask DP for the Traveling Salesperson Problem on N cities?", "O(N^2)", "O(N * 2^N)", "O(N!)", "O(2^N)", "B", "Bitmask DP tracks (visited_mask, current_city), which has 2^N * N states.", 60),

    # --- AIML: Probability & Statistics ---
    ("Probability & Statistics", "beginner", "If a fair 6-sided die is rolled once, what is the probability of rolling an even number?", "1/6", "1/3", "1/2", "2/3", "C", "The even outcomes are {2, 4, 6}, which is 3 out of 6 equally likely outcomes = 1/2.", 30),
    ("Probability & Statistics", "beginner", "What is the mean of the dataset [4, 8, 6, 10, 12]?", "6", "8", "9", "10", "B", "Sum = 4 + 8 + 6 + 10 + 12 = 40; dividing by 5 gives 8.", 30),
    ("Probability & Statistics", "beginner", "The sum of probabilities of all mutually exclusive and exhaustive outcomes in a sample space equals:", "0", "0.5", "1", "Infinity", "C", "By probability axioms, total probability across the entire sample space is always 1.", 25),
    ("Probability & Statistics", "intermediate", "Bayes' theorem computes P(A|B) as:", "P(B|A) * P(B) / P(A)", "P(B|A) * P(A) / P(B)", "P(A) + P(B) - P(A and B)", "P(A) * P(B)", "B", "Bayes' rule states P(A|B) = [P(B|A) * P(A)] / P(B), updating prior P(A) with likelihood P(B|A).", 45),
    ("Probability & Statistics", "intermediate", "Which metric is most robust against extreme outliers?", "Arithmetic Mean", "Median", "Range", "Variance", "B", "The median depends only on the middle rank(s) and is unaffected by extreme values at the tails.", 40),
    ("Probability & Statistics", "intermediate", "If two events A and B are independent, what is P(A and B)?", "P(A) + P(B)", "P(A) * P(B)", "P(A) / P(B)", "0", "B", "Independence means P(A|B) = P(A), so P(A and B) = P(A) * P(B).", 35),
    ("Probability & Statistics", "advanced", "In Bayesian Knowledge Tracing (BKT), what do P(G) and P(S) represent?", "Gradient and Step size", "Guess probability (correct despite unmastered) and Slip probability (incorrect despite mastered)", "Gain and Support", "Gaussian mean and Standard deviation", "B", "BKT models noisy observations with P(Guess) = P(correct | unmastered) and P(Slip) = P(incorrect | mastered).", 55),
    ("Probability & Statistics", "advanced", "If random variable X has variance 9, what is the variance of Y = 2X + 5?", "18", "23", "36", "41", "C", "Var(aX + b) = a^2 * Var(X) = 2^2 * 9 = 36 (adding a constant shifts mean, not variance).", 55),
    ("Probability & Statistics", "advanced", "According to the Central Limit Theorem, the sampling distribution of the sample mean approaches:", "A Uniform distribution", "A Normal distribution as sample size n grows large", "A Poisson distribution", "An Exponential distribution", "B", "Regardless of population shape (with finite variance), the sample mean distribution converges to Normal as n increases.", 50),

    # --- AIML: Supervised Learning ---
    ("Supervised Learning", "beginner", "Which type of machine learning uses labeled input-output pairs during training?", "Unsupervised learning", "Supervised learning", "Reinforcement learning", "Clustering", "B", "Supervised learning learns a mapping from input features X to known target labels y.", 30),
    ("Supervised Learning", "beginner", "Logistic Regression is primarily used for which type of task?", "Clustering", "Classification", "Dimensionality reduction", "Association rule mining", "B", "Despite its name, Logistic Regression outputs class probabilities via the sigmoid function for classification.", 35),
    ("Supervised Learning", "beginner", "Random Forest builds an ensemble of which base learners?", "Linear Regressors", "Decision Trees", "K-Means Clusters", "Support Vectors", "B", "Random Forest trains multiple Decision Trees on bootstrap samples and feature subsets, then aggregates predictions.", 35),
    ("Supervised Learning", "intermediate", "How does Random Forest reduce variance compared to a single deep Decision Tree?", "By removing all features", "By bagging (bootstrap aggregating) and random feature subsampling across trees", "By using a single split only", "By increasing learning rate", "B", "Averaging decorrelated trees trained on bootstrap samples cancels individual tree variance without greatly increasing bias.", 50),
    ("Supervised Learning", "intermediate", "What does L2 (Ridge) regularization add to the linear regression loss function?", "Sum of absolute weights (lambda * sum |w_i|)", "Sum of squared weights (lambda * sum w_i^2)", "Number of trees", "Logarithm of features", "B", "L2 regularization penalizes the squared L2 norm of weights, shrinking large coefficients smoothly.", 45),
    ("Supervised Learning", "intermediate", "Why is feature scaling (e.g., StandardScaler) important for Logistic Regression with regularization?", "Tree splits require normalized features", "Features on larger numeric scales would otherwise be penalized unequally by weight regularization", "It increases dataset size", "It removes missing labels", "B", "Regularization penalizes coefficient magnitude; unscaled features distort coefficient magnitudes and slow gradient convergence.", 50),
    ("Supervised Learning", "advanced", "What is Out-Of-Bag (OOB) error in a Random Forest?", "Error on test samples outside the training domain", "Validation error measured for each sample using only trees whose bootstrap sample excluded it", "Training error on the root node", "Error after pruning all leaves", "B", "Each bootstrap draw omits ~36.8% of samples; predicting those samples using trees that didn't train on them gives an unbiased internal error estimate.", 60),
    ("Supervised Learning", "advanced", "Which loss function does binary Logistic Regression minimize?", "Mean Squared Error", "Binary Cross-Entropy (Log Loss)", "Hinge Loss", "Cosine Distance", "B", "Maximum likelihood estimation of Bernoulli labels under a sigmoid model yields Binary Cross-Entropy / Log Loss.", 50),
    ("Supervised Learning", "advanced", "What happens when a Decision Tree is allowed to grow with unlimited depth and min_samples_leaf=1?", "High bias and underfitting", "Low bias and high variance (overfitting to training noise)", "Zero training accuracy", "Perfect generalization on unseen test data", "B", "Unconstrained trees memorize training examples including noise, leading to high variance and poor test generalization.", 50),

    # --- AIML: Model Evaluation & Generalization ---
    ("Model Evaluation & Generalization", "beginner", "Why do we split data into separate training and test sets?", "To double dataset size", "To evaluate how well the model generalizes to unseen data", "To speed up CSV loading", "To remove duplicate columns", "B", "Testing on held-out data estimates true generalization performance rather than memorization.", 30),
    ("Model Evaluation & Generalization", "beginner", "Which metric measures the fraction of predicted positives that are actually positive?", "Recall", "Precision", "Specificity", "MAE", "B", "Precision = TP / (TP + FP), measuring exactness of positive predictions.", 35),
    ("Model Evaluation & Generalization", "beginner", "Which metric is commonly used to evaluate regression models in original target units?", "F1-score", "ROC-AUC", "Root Mean Squared Error (RMSE) or MAE", "Confusion Matrix", "C", "MAE and RMSE measure average prediction error magnitude in the same units as the regression target.", 35),
    ("Model Evaluation & Generalization", "intermediate", "What is data leakage in machine learning?", "Saving models to disk", "Information from the test set or future target leaking into training or feature preprocessing", "Using k-fold cross-validation", "Dropping rows with NaN values", "B", "Fitting scalers/imputers before train/test split or including post-outcome variables leaks test/target signal and inflates metrics.", 45),
    ("Model Evaluation & Generalization", "intermediate", "When a dataset has severe class imbalance (e.g., 98% negative, 2% positive), why is accuracy misleading?", "Accuracy cannot be computed for binary tasks", "A trivial model predicting all negatives gets 98% accuracy while failing completely on positives", "Precision becomes negative", "Accuracy ignores true negatives", "B", "With imbalanced classes, Precision, Recall, F1, PR-AUC, or ROC-AUC are far more informative than raw accuracy.", 45),
    ("Model Evaluation & Generalization", "intermediate", "What does k-fold Cross-Validation do?", "Trains only on 10% of data", "Partitions training data into k folds, training/validating k times and averaging metrics", "Replaces the need for a test set permanently", "Tunes hyperparameters randomly without validation", "B", "k-fold CV rotates validation folds across the training set to obtain lower-variance model selection estimates.", 45),
    ("Model Evaluation & Generalization", "advanced", "What does a ROC-AUC score of 0.50 indicate for a binary classifier?", "Perfect classification", "Performance no better than random guessing", "50% false positives only", "Severe data leakage", "B", "ROC-AUC measures the probability a random positive ranks above a random negative; 0.50 equals random ranking.", 45),
    ("Model Evaluation & Generalization", "advanced", "How do you prevent preprocessing data leakage inside Scikit-learn cross-validation?", "Scale the full DataFrame first, then call cross_val_score", "Wrap preprocessing (e.g., StandardScaler, SimpleImputer) and the estimator inside a Pipeline", "Use random_state=0", "Drop the test set completely", "B", "A scikit-learn Pipeline fits transformers strictly on each training fold before transforming the corresponding validation fold.", 55),
    ("Model Evaluation & Generalization", "advanced", "If training R^2 is 0.99 and test R^2 is 0.42, what is the primary diagnosis?", "High bias (underfitting)", "High variance (overfitting)", "Class imbalance", "Target scaling error", "B", "A massive gap between near-perfect training fit and weak test R^2 is classic overfitting / high variance.", 45),
]


# Curated Learning Resources with verified legitimate educational URLs (canonical official/open platforms)
# Format: (topic_name, title, resource_type, difficulty, summary, content_markdown, url, source_name, est_minutes)
RESOURCES: List[Tuple[str, str, str, str, str, str, Optional[str], str, int]] = [
    (
        "Arithmetic & Linear Equations",
        "Foundations of Linear Equations & Balancing",
        "notes",
        "beginner",
        "Step-by-step guide to isolating variables, order of operations, and ratio word problems.",
        """### Linear Equations Core Rules
1. **Balance Principle**: Whatever operation you apply to one side of an equation (`+`, `-`, `*`, `/`), apply identically to the other side.
2. **PEMDAS Order**: Parentheses -> Exponents -> Multiplication/Division (left to right) -> Addition/Subtraction.
3. **Ratios & Percentages**: Convert percentages to decimals (`25% = 0.25`) before multiplying.

#### Worked Example
Solve `4(x - 2) = 2x + 10`:
- Expand: `4x - 8 = 2x + 10`
- Subtract `2x`: `2x - 8 = 10`
- Add `8`: `2x = 18` -> `x = 9`""",
        "https://www.khanacademy.org/math/algebra-basics/alg-basics-linear-equations-and-inequalities",
        "Khan Academy",
        15,
    ),
    (
        "Arithmetic & Linear Equations",
        "Khan Academy: Pre-Algebra & Equations",
        "video",
        "beginner",
        "Interactive video lessons and practice exercises on equations, ratios, and percentages.",
        "Follow the guided video series on linear equations and proportional reasoning, then return to attempt an Adaptive Quiz.",
        "https://www.khanacademy.org/math/pre-algebra",
        "Khan Academy",
        20,
    ),
    (
        "Algebra",
        "Algebra Essentials: Factoring, Quadratics & Systems",
        "notes",
        "beginner",
        "Master factoring identities, quadratic formula, discriminant analysis, and linear systems.",
        """### Key Algebraic Identities
- **Difference of Squares**: `a^2 - b^2 = (a + b)(a - b)`
- **Quadratic Formula**: For `ax^2 + bx + c = 0`, `x = (-b +/- sqrt(b^2 - 4ac)) / (2a)`
- **Discriminant (`D = b^2 - 4ac`)**:
  - `D > 0`: 2 distinct real roots
  - `D = 0`: 1 repeated real root
  - `D < 0`: 2 complex roots

#### Inequality Golden Rule
When multiplying or dividing both sides of an inequality by a **negative** number, always flip the inequality direction (`<=` becomes `>=`).""",
        "https://www.khanacademy.org/math/algebra",
        "Khan Academy",
        20,
    ),
    (
        "Algebra",
        "MIT OpenCourseWare: Algebra & Linear Modeling",
        "article",
        "intermediate",
        "Structured university-level conceptual notes on algebraic structures and functions.",
        "Review function composition `f(g(x))`, systems of equations, and Vieta's root-coefficient relationships.",
        "https://ocw.mit.edu/courses/mathematics/",
        "MIT OpenCourseWare",
        25,
    ),
    (
        "Calculus Foundations",
        "Derivatives, Chain Rule & Integration Basics",
        "notes",
        "intermediate",
        "Concise summary of limits, differentiation rules, optimization, and definite integrals.",
        """### Differentiation & Integration Toolkit
- **Power Rule**: `d/dx (x^n) = n * x^(n-1)`
- **Product Rule**: `(fg)' = f'g + fg'`
- **Chain Rule**: `d/dx [f(g(x))] = f'(g(x)) * g'(x)`
- **Fundamental Theorem of Calculus**: `integral_a^b f(x) dx = F(b) - F(a)`

#### Optimization Checklist
1. Compute `f'(x)` and solve `f'(x) = 0` for critical points.
2. Check `f''(x)`: positive means local minimum, negative means local maximum.""",
        "https://www.3blue1brown.com/topics/calculus",
        "3Blue1Brown",
        25,
    ),
    (
        "Calculus Foundations",
        "Khan Academy: Differential & Integral Calculus",
        "video",
        "beginner",
        "Visual intuition and worked problems covering limits, derivatives, and area under curves.",
        "Watch the Essence of Calculus and practice limit evaluation before attempting Intermediate or Advanced calculus quizzes.",
        "https://www.khanacademy.org/math/calculus-1",
        "Khan Academy",
        30,
    ),
    (
        "Python Basics & Control Flow",
        "Python Data Structures & Comprehensions Guide",
        "notes",
        "beginner",
        "Quick reference for lists, tuples, dicts, sets, slicing, and list comprehensions.",
        """### Core Built-in Types
| Type | Mutable? | Ordered? | Lookup |
|---|---|---|---|
| `list` | Yes | Yes | `O(1)` by index |
| `tuple` | No | Yes | `O(1)` by index |
| `dict` | Yes | Insertion-ordered | `O(1)` avg by key |
| `set` | Yes | No | `O(1)` avg membership |

#### List Comprehension Pattern
```python
squares_of_odds = [x**2 for x in range(10) if x % 2 == 1]
```
Avoid mutating a list while iterating directly over it; iterate over a copy (`lst[:]`) or build a new list.""",
        "https://docs.python.org/3/tutorial/datastructures.html",
        "Official Python Docs",
        15,
    ),
    (
        "Python Basics & Control Flow",
        "Official Python Tutorial: Control Flow",
        "article",
        "beginner",
        "Authoritative guide to loops, slicing, range(), and Pythonic idioms.",
        "Review official Python documentation on `if/elif/else`, `for` loops, `break/continue`, and comprehensions.",
        "https://docs.python.org/3/tutorial/controlflow.html",
        "Official Python Docs",
        20,
    ),
    (
        "Functions & Recursion",
        "Functions, Closures, *args/**kwargs & Memoization",
        "notes",
        "intermediate",
        "Deep dive into scope rules, mutable default pitfalls, recursion, and LRU caching.",
        """### Best Practices for Python Functions
1. **Never use mutable defaults**: Write `def add(x, items=None):` and initialize `items = items or []` inside.
2. **Recursion + Memoization**: Use `@functools.lru_cache(maxsize=None)` to avoid exponential recomputation on overlapping subproblems.
3. **Late Binding in Closures**: Bind loop variables explicitly (`lambda x=i: x`) when creating callbacks inside loops.""",
        "https://docs.python.org/3/library/functools.html",
        "Official Python Docs",
        20,
    ),
    (
        "Functions & Recursion",
        "Real Python: Defining Your Own Python Function",
        "article",
        "beginner",
        "Clear tutorials on parameter passing, return values, docstrings, and recursion.",
        "Study parameter unpacking (`*args`, `**kwargs`) and recursive call stacks.",
        "https://realpython.com/defining-your-own-python-function/",
        "Real Python",
        20,
    ),
    (
        "Object-Oriented Programming",
        "Python OOP: Classes, Inheritance, MRO & Properties",
        "notes",
        "intermediate",
        "Structured guide to __init__, super(), classmethod vs staticmethod, @property, and __slots__.",
        """### Object-Oriented Design in Python
- **`self` vs `cls`**: Instance methods take `self`; `@classmethod` takes `cls`; `@staticmethod` takes neither.
- **Cooperative Inheritance**: Always prefer `super().__init__()` so C3 Method Resolution Order (MRO) runs cleanly.
- **Validation via `@property`**: Expose clean attributes while validating assignments in `@attr.setter`.""",
        "https://docs.python.org/3/tutorial/classes.html",
        "Official Python Docs",
        25,
    ),
    (
        "Object-Oriented Programming",
        "Real Python: Object-Oriented Programming in Python 3",
        "article",
        "intermediate",
        "Comprehensive examples covering classes, inheritance, and polymorphism.",
        "Explore practical OOP design patterns and how polymorphism keeps application code extensible.",
        "https://realpython.com/python3-object-oriented-programming/",
        "Real Python",
        25,
    ),
    (
        "Arrays & Complexity Analysis",
        "Big-O Notation, Two Pointers & Kadane's Algorithm",
        "notes",
        "beginner",
        "Master asymptotic runtime analysis, binary search, hashing, and linear array patterns.",
        """### Complexity Cheat Sheet
- `O(1)`: Array indexing, hash table average lookup
- `O(log n)`: Binary search on sorted arrays
- `O(n)`: Two pointers, Kadane's maximum subarray
- `O(n log n)`: Merge sort, comparison sorting lower bound

#### Amortized Growth
Dynamic arrays double capacity on resize, making `n` appends cost `O(n)` total (`O(1)` amortized per append).""",
        "https://visualgo.net/en/sorting",
        "VisuAlgo",
        20,
    ),
    (
        "Arrays & Complexity Analysis",
        "VisuAlgo: Interactive Sorting & Array Visualizations",
        "practice",
        "intermediate",
        "Step-by-step animations of sorting, binary search, and linear data structures.",
        "Experiment with interactive animations of Merge Sort and Binary Search to solidify time-complexity intuition.",
        "https://visualgo.net/en",
        "VisuAlgo",
        20,
    ),
    (
        "Trees & Graphs",
        "Graph Traversals, Shortest Paths & Topological Sort",
        "notes",
        "intermediate",
        "When to use BFS vs DFS, Dijkstra vs Bellman-Ford, and Union-Find for MSTs.",
        """### Graph Algorithm Selection Matrix
| Problem | Algorithm | Constraint | Complexity |
|---|---|---|---|
| Unweighted shortest path | **BFS** (Queue) | None | `O(V + E)` |
| Weighted shortest path | **Dijkstra** (Min-Heap) | Non-negative weights | `O((V + E) log V)` |
| Negative weights / cycle check | **Bellman-Ford** | No negative cycle for path | `O(V * E)` |
| Dependency ordering | **Topological Sort** | Must be a DAG | `O(V + E)` |
| Minimum Spanning Tree | **Kruskal + Union-Find** | Undirected weighted | `O(E log E)` |""",
        "https://visualgo.net/en/graphds",
        "VisuAlgo",
        25,
    ),
    (
        "Trees & Graphs",
        "MIT OCW: Introduction to Algorithms (Graphs & Trees)",
        "video",
        "advanced",
        "Lecture notes and videos on BFS, DFS, Dijkstra, and Bellman-Ford.",
        "Review MIT OCW 6.006 materials on shortest paths and balanced binary search trees.",
        "https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/",
        "MIT OpenCourseWare",
        30,
    ),
    (
        "Dynamic Programming",
        "Dynamic Programming Patterns: Memoization to Bitmask DP",
        "notes",
        "intermediate",
        "How to identify DP states, transitions, and space optimizations across classic problems.",
        """### 4-Step DP Framework
1. **Define State**: What minimal parameters uniquely specify a subproblem? (e.g., `dp[i][w]`)
2. **Recurrence Transition**: Express `dp[state]` using smaller subproblems.
3. **Base Cases**: Initialize `dp[0]` or empty subproblems carefully.
4. **Order / Space Optimization**: Iterate bottom-up or memoize top-down; compress 2D tables to 1D when only previous rows/capacities are needed.""",
        "https://cp-algorithms.com/dynamic_programming/intro-to-dp.html",
        "CP-Algorithms",
        25,
    ),
    (
        "Dynamic Programming",
        "CP-Algorithms: Knapsack & Sequence DP Guide",
        "article",
        "advanced",
        "Detailed proofs and implementations for 0/1 Knapsack, LCS, and O(n log n) LIS.",
        "Study state compression techniques and how binary search optimizes Longest Increasing Subsequence.",
        "https://cp-algorithms.com/",
        "CP-Algorithms",
        30,
    ),
    (
        "Probability & Statistics",
        "Probability, Bayes' Theorem & BKT Foundations",
        "notes",
        "beginner",
        "Core probability rules, conditional probability, variance properties, and how BKT uses Bayes' rule.",
        """### Bayes' Theorem & Knowledge Tracing
$$P(A|B) = \\frac{P(B|A) \\cdot P(A)}{P(B)}$$

In **Bayesian Knowledge Tracing (BKT)**, AI Tutor treats *Mastered* as latent state `L_t` and your quiz answer as evidence:
- **Guess `P(G)`**: Answering right when not yet mastered.
- **Slip `P(S)`**: Answering wrong despite having mastered the concept.
- **Transit `P(T)`**: Probability of learning the skill after an opportunity.""",
        "https://www.khanacademy.org/math/statistics-probability",
        "Khan Academy",
        20,
    ),
    (
        "Probability & Statistics",
        "Seeing Theory: Visual Introduction to Probability",
        "practice",
        "intermediate",
        "Interactive visualizations of conditional probability, expectation, variance, and CLT.",
        "Explore Brown University's Seeing Theory interactive chapters on Bayes' rule and the Central Limit Theorem.",
        "https://seeing-theory.brown.edu/",
        "Brown University (Seeing Theory)",
        20,
    ),
    (
        "Supervised Learning",
        "Random Forest, Logistic Regression & Regularization",
        "notes",
        "intermediate",
        "Understand how AI Tutor's ML models work under the hood.",
        """### Comparing Linear vs Ensemble Models
- **Logistic Regression**: Models log-odds linearly and applies sigmoid `1 / (1 + e^-z)`. Benefits strongly from `StandardScaler` and L2 regularization.
- **Random Forest**: Combines many decision trees trained on bootstrap samples (bagging) + random feature subsets, reducing variance and capturing nonlinear interactions.
- **Out-of-Bag (OOB) Validation**: Uses the ~36.8% excluded samples per tree for built-in validation.""",
        "https://scikit-learn.org/stable/supervised_learning.html",
        "Scikit-Learn Docs",
        25,
    ),
    (
        "Supervised Learning",
        "Scikit-Learn User Guide: Ensemble Methods",
        "article",
        "intermediate",
        "Official documentation on RandomForestRegressor, RandomForestClassifier, and hyperparameters.",
        "Study `n_estimators`, `max_depth`, and `oob_score` in Scikit-learn's official ensemble guide.",
        "https://scikit-learn.org/stable/modules/ensemble.html",
        "Scikit-Learn Docs",
        25,
    ),
    (
        "Model Evaluation & Generalization",
        "Preventing Data Leakage & Choosing Evaluation Metrics",
        "notes",
        "intermediate",
        "Learn why Scikit-learn Pipelines, train/test splits, and ROC-AUC/RMSE matter.",
        """### Golden Rules of ML Evaluation
1. **Split Before Preprocessing**: Fit `SimpleImputer` and `StandardScaler` ONLY on `X_train` (via `Pipeline`), never on the full dataset.
2. **Regression Metrics**: Use **MAE**, **RMSE**, and **R^2** on held-out test data.
3. **Classification Metrics**: Under class imbalance, inspect **Precision**, **Recall**, **F1-score**, and **ROC-AUC** rather than accuracy alone.
4. **Diagnosis**: High train score + low test score = **Overfitting (High Variance)**.""",
        "https://scikit-learn.org/stable/common_pitfalls.html",
        "Scikit-Learn Docs",
        20,
    ),
    (
        "Model Evaluation & Generalization",
        "Scikit-Learn: Cross-Validation & Pipelines",
        "article",
        "advanced",
        "Official guide to leak-free pipelines and stratified k-fold cross-validation.",
        "Read Scikit-learn's official pitfalls and cross-validation documentation.",
        "https://scikit-learn.org/stable/modules/cross_validation.html",
        "Scikit-Learn Docs",
        25,
    ),
]


def seed_curriculum_data(db_path: Optional[Path] = None) -> None:
    """Idempotently populate subjects, topics, questions, and learning resources."""
    with db_session(db_path) as conn:
        # 1. Insert subjects
        subject_map: Dict[str, int] = {}
        for subj in SUBJECTS:
            conn.execute(
                """
                INSERT OR IGNORE INTO subjects (name, code, description, icon, category, estimated_hours, tags)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    subj["name"],
                    subj["code"],
                    subj["description"],
                    subj["icon"],
                    subj["category"],
                    subj["estimated_hours"],
                    subj["tags"],
                ),
            )
            conn.execute(
                """
                UPDATE subjects
                SET category = ?, estimated_hours = ?, tags = ?
                WHERE code = ?
                """,
                (subj["category"], subj["estimated_hours"], subj["tags"], subj["code"]),
            )
            row = conn.execute(
                "SELECT id FROM subjects WHERE code = ?", (subj["code"],)
            ).fetchone()
            subject_map[subj["code"]] = int(row["id"])

        # 2. Insert topics first without prerequisite_topic_id, then resolve prerequisites
        topic_map: Dict[str, int] = {}
        for subj_code, name, desc, _prereq, order_idx, p_i, p_t, p_g, p_s in TOPICS:
            subj_id = subject_map[subj_code]
            conn.execute(
                """
                INSERT OR IGNORE INTO topics (
                    subject_id, name, description, order_index,
                    bkt_p_init, bkt_p_transit, bkt_p_guess, bkt_p_slip
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (subj_id, name, desc, order_idx, p_i, p_t, p_g, p_s),
            )
            row = conn.execute(
                "SELECT id FROM topics WHERE subject_id = ? AND name = ?",
                (subj_id, name),
            ).fetchone()
            topic_map[name] = int(row["id"])

        for _subj_code, name, _desc, prereq_name, *_rest in TOPICS:
            if prereq_name and prereq_name in topic_map:
                conn.execute(
                    "UPDATE topics SET prerequisite_topic_id = ? WHERE id = ?",
                    (topic_map[prereq_name], topic_map[name]),
                )

        # 3. Insert questions
        for (
            topic_name,
            diff,
            q_text,
            opt_a,
            opt_b,
            opt_c,
            opt_d,
            correct,
            explanation,
            est_sec,
        ) in QUESTIONS:
            topic_id = topic_map[topic_name]
            conn.execute(
                """
                INSERT OR IGNORE INTO questions (
                    topic_id, difficulty, question_text,
                    option_a, option_b, option_c, option_d,
                    correct_option, explanation, estimated_time_sec
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    topic_id,
                    diff,
                    q_text,
                    opt_a,
                    opt_b,
                    opt_c,
                    opt_d,
                    correct,
                    explanation,
                    est_sec,
                ),
            )

        # 4. Insert learning resources
        for (
            topic_name,
            title,
            res_type,
            diff,
            summary,
            content_md,
            url,
            source_name,
            est_min,
        ) in RESOURCES:
            topic_id = topic_map[topic_name]
            conn.execute(
                """
                INSERT OR IGNORE INTO learning_resources (
                    topic_id, title, resource_type, difficulty,
                    summary, content_markdown, url, source_name, estimated_minutes
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    topic_id,
                    title,
                    res_type,
                    diff,
                    summary,
                    content_md,
                    url,
                    source_name,
                    est_min,
                ),
            )
