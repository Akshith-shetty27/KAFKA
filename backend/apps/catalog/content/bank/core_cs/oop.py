"""OOP: 40 more questions (classes, the four pillars, binding, SOLID, design patterns, Java/C++ specifics)."""

from . import concept, mcq

QUESTIONS = [
    # ---------------------------------------------------------------- multiple choice
    mcq(
        "oop-object-mcq", "What is an object?",
        "In object-oriented programming, an object is…",
        ["A blueprint for creating classes", "An instance of a class", "A function inside a class", "A file containing a class"], "B",
        """
        A **class** is the blueprint (fields and methods); an **object** is a concrete instance created from
        it, with its own values. `Car` is a class; `myCar = new Car("red")` is an object.
        """,
    ),
    mcq(
        "oop-encapsulation-mcq", "Bundling data with methods",
        "Making a class's fields `private` and exposing them only through methods like `deposit()` and `getBalance()` is…",
        ["Inheritance", "Encapsulation", "Polymorphism", "Overloading"], "B",
        """
        **Encapsulation** bundles data with the methods that act on it and hides the data, so it can only
        change in valid ways — `deposit()` can reject negative amounts; a public `balance` field couldn't.
        """,
    ),
    mcq(
        "oop-abstraction-mcq", "Hiding how it works",
        "A `Car` class exposes `start()`; callers don't know or care how the ignition and fuel injection work. This mainly illustrates…",
        ["Abstraction", "Inheritance", "Overriding", "Composition"], "A",
        """
        **Abstraction** shows *what* an object does and hides *how*. Abstract classes and interfaces are the
        tools; the payoff is that callers keep working when the implementation changes.
        """,
    ),
    mcq(
        "oop-constructor-return-mcq", "Constructor return type",
        "What is the return type of a constructor in Java or C++?",
        ["void", "The class type", "It has no return type", "int"], "C",
        """
        A constructor has **no return type** — not even `void`. Writing `void Car() {}` in Java creates an
        ordinary method named `Car`, not a constructor.
        """,
    ),
    mcq(
        "oop-static-method-mcq", "Static methods",
        "Which is true of a static method?",
        [
            "It can only be called on an object",
            "It belongs to the class and can't use instance fields directly",
            "It is always private",
            "It can be overridden like an instance method",
        ], "B",
        """
        A **static** method belongs to the class (`Math.max(a, b)`); there's no `this`, so it can't touch
        instance fields without an object. Static methods are **hidden**, not overridden, in subclasses.
        """,
    ),
    mcq(
        "oop-final-class-mcq", "A final class",
        "In Java, what does declaring a class `final` do?",
        ["Its fields can't change", "It can't be subclassed", "It can't be instantiated", "All its methods become static"], "B",
        """
        A **final class** can't be extended (`String` is final). A `final` method can't be overridden; a
        `final` variable can't be reassigned. "Can't be instantiated" describes an abstract class.
        """,
    ),
    mcq(
        "oop-protected-mcq", "Java protected access",
        "In Java, a `protected` member is accessible from…",
        [
            "Its own class only",
            "Its own package and subclasses (even in other packages)",
            "Subclasses only",
            "Everywhere",
        ], "B",
        """
        Java access, from least to most open: **private** (class) → **default** (package) → **protected**
        (package + subclasses) → **public** (everywhere). Note that Java's `protected` includes the package,
        unlike C++.
        """,
    ),
    mcq(
        "oop-overloading-binding-mcq", "When is overloading resolved?",
        "Which method an overloaded call refers to (e.g. `add(int, int)` vs `add(double, double)`) is decided…",
        ["At compile time", "At run time", "By the garbage collector", "Randomly"], "A",
        """
        **Overloading** is resolved by the compiler from the argument types — **compile-time (static)
        polymorphism**. **Overriding** is resolved at run time from the object's actual type.
        """,
    ),
    mcq(
        "oop-cpp-virtual-mcq", "Runtime polymorphism in C++",
        "In C++, `Base* p = new Derived(); p->draw();` calls `Derived::draw` only if `draw` in `Base` is…",
        ["static", "virtual", "inline", "const"], "B",
        """
        Without `virtual`, C++ binds the call statically to `Base::draw` (from the pointer's type). With
        `virtual`, the call goes through the **vtable** and uses the object's real type. (In Java every
        non-static, non-final, non-private method is virtual by default.)
        """,
    ),
    mcq(
        "oop-pure-virtual-mcq", "Pure virtual functions",
        "A C++ class with at least one pure virtual function (`virtual void area() = 0;`) is…",
        ["A final class", "An abstract class that can't be instantiated", "A template class", "A friend class"], "B",
        """
        A **pure virtual** function has no implementation in the base class, so the class is **abstract** —
        you can't create objects of it, only of derived classes that implement every pure virtual function.
        """,
    ),
    mcq(
        "oop-virtual-destructor-mcq", "Why a virtual destructor?",
        "Why should a C++ base class meant for inheritance have a virtual destructor?",
        [
            "So objects can't be deleted",
            "So deleting a derived object through a base pointer runs the derived destructor too",
            "To make the class abstract",
            "To speed up destruction",
        ], "B",
        """
        `Base* p = new Derived(); delete p;` — if `~Base()` isn't virtual, only `~Base()` runs and the
        derived part's resources leak (undefined behaviour). A **virtual destructor** makes `delete` call
        `~Derived()` and then `~Base()`.
        """,
        "medium",
    ),
    mcq(
        "oop-has-a-mcq", "Car and Engine",
        "\"A Car has an Engine\" is best modelled with…",
        ["Inheritance (Car extends Engine)", "Composition (Car holds an Engine field)", "An interface", "A static method"], "B",
        """
        **is-a** → inheritance (a `Car` *is a* `Vehicle`). **has-a** → composition (a `Car` *has an*
        `Engine`). Making `Car extends Engine` would be wrong: a car isn't a kind of engine.
        """,
    ),
    mcq(
        "oop-java-multiple-inheritance-mcq", "Multiple inheritance in Java",
        "Java allows a class to inherit from multiple…",
        ["Classes", "Interfaces", "Abstract classes", "Final classes"], "B",
        """
        A Java class `extends` **one** class but can `implements` **many interfaces**. This avoids the
        diamond problem for state; for conflicting `default` methods the class must override and choose.
        """,
    ),
    mcq(
        "oop-super-mcq", "The super keyword",
        "In Java, `super(name)` as the first line of a constructor…",
        [
            "Creates a new parent object",
            "Calls the parent class's constructor",
            "Calls the same class's other constructor",
            "Makes the class abstract",
        ], "B",
        """
        `super(...)` calls the **parent constructor** so the inherited part is initialised first;
        `super.method()` calls the parent's version of an overridden method. `this(...)` calls another
        constructor of the same class.
        """,
    ),
    mcq(
        "oop-this-mcq", "The this keyword",
        "Inside `void setName(String name) { this.name = name; }`, what does `this.name` refer to?",
        ["The parameter", "The current object's field", "A static variable", "The parent class's field"], "B",
        """
        The parameter `name` **shadows** the field. `this` is a reference to the current object, so
        `this.name` is the field and plain `name` is the parameter.
        """,
    ),
    mcq(
        "oop-srp-mcq", "Too many responsibilities",
        "A `Report` class builds the report, saves it to disk and emails it. Which SOLID principle does this break?",
        ["Single responsibility", "Open/closed", "Liskov substitution", "Interface segregation"], "A",
        """
        **SRP**: a class should have one reason to change. Formatting, storage and email change for different
        reasons, so split them into `ReportBuilder`, `ReportStore` and `ReportMailer`.
        """,
    ),
    mcq(
        "oop-ocp-mcq", "Editing an if-else for every new type",
        "`area(shape)` uses `if shape.type == 'circle' … elif 'square' …`, and adding a triangle means editing it. Which principle is violated?",
        ["Single responsibility", "Open/closed", "Dependency inversion", "Interface segregation"], "B",
        """
        **Open/closed**: open for extension, closed for modification. Give each shape its own `area()`
        (polymorphism); a new `Triangle` class adds behaviour without touching existing code.
        """,
    ),
    mcq(
        "oop-dip-mcq", "Depend on abstractions",
        "`OrderService` takes a `PaymentGateway` interface in its constructor instead of creating `RazorpayClient` itself. This follows…",
        ["Liskov substitution", "Dependency inversion", "Single responsibility", "Encapsulation"], "B",
        """
        **Dependency inversion**: high-level code depends on an **abstraction**, not a concrete class. Any
        gateway (or a fake one in tests) can be passed in — that passing is called *dependency injection*.
        """,
    ),
    mcq(
        "oop-isp-mcq", "Methods a class doesn't need",
        "A `Printer` interface has `print()`, `scan()` and `fax()`, forcing a simple printer to implement `scan()` and `fax()` with errors. Which principle is broken?",
        ["Interface segregation", "Open/closed", "Single responsibility", "DRY"], "A",
        """
        **Interface segregation**: clients shouldn't depend on methods they don't use. Split it into
        `Printable`, `Scannable` and `Faxable`; a multifunction device implements all three.
        """,
    ),
    mcq(
        "oop-singleton-mcq", "Only one instance",
        "Which design pattern ensures a class has only one instance and gives global access to it?",
        ["Factory", "Singleton", "Observer", "Adapter"], "B",
        """
        **Singleton**: private constructor plus a static `getInstance()`. Used for things like a config or
        logger. Use sparingly — it's global state and makes testing harder.
        """,
    ),
    mcq(
        "oop-factory-mcq", "Creating objects without naming the class",
        "`NotificationFactory.create(\"sms\")` returns an `SmsNotification` and the caller only sees a `Notification` interface. Which pattern is this?",
        ["Singleton", "Factory", "Decorator", "Observer"], "B",
        """
        A **Factory** hides *which* concrete class is created. Callers depend on the interface, and adding a
        new type changes only the factory.
        """,
    ),
    mcq(
        "oop-observer-mcq", "Notify on change",
        "A YouTube channel notifies all subscribers when it uploads a video. Which pattern models this?",
        ["Strategy", "Observer", "Builder", "Proxy"], "B",
        """
        **Observer** (publish–subscribe): the subject keeps a list of observers and calls each one when its
        state changes. Event listeners in UI frameworks work this way.
        """,
    ),
    mcq(
        "oop-strategy-mcq", "Swap the algorithm at run time",
        "A navigation app lets you switch between fastest, shortest and no-tolls routing, each a separate class behind one `RouteStrategy` interface. Which pattern is this?",
        ["Strategy", "Singleton", "Template method", "Adapter"], "A",
        """
        **Strategy**: a family of interchangeable algorithms behind one interface, chosen at run time —
        composition instead of a growing `if-else`.
        """,
    ),
    mcq(
        "oop-override-output-mcq", "Output: overriding",
        "What does this Java code print?\n\n```java\nclass A { void show() { System.out.println(\"A\"); } }\nclass B extends A { void show() { System.out.println(\"B\"); } }\n\nA obj = new B();\nobj.show();\n```",
        ["A", "B", "AB", "Compile error"], "B",
        """
        `show` is overridden, and instance methods are chosen by the **object's actual type** at run time
        (dynamic dispatch). The object is a `B`, so it prints **B** even though the variable is declared as `A`.
        """,
        "medium",
    ),
    mcq(
        "oop-static-hiding-mcq", "Output: static methods",
        "What does this Java code print?\n\n```java\nclass A { static void hi() { System.out.println(\"A\"); } }\nclass B extends A { static void hi() { System.out.println(\"B\"); } }\n\nA obj = new B();\nobj.hi();\n```",
        ["A", "B", "AB", "Compile error"], "A",
        """
        Static methods aren't overridden — they're **hidden**, and the call is bound at compile time by the
        **declared type** `A`. It prints **A**. (Calling a static method through an object works but compilers
        warn about it; write `A.hi()`.)
        """,
        "medium",
    ),
    # ---------------------------------------------------------------- explain in your own words
    concept(
        "oop-class-vs-object", "Class vs object",
        "Explain the difference between a class and an object with an example.",
        """
        - **Class** — a blueprint or template: which data (fields) and behaviour (methods) its objects have.
          It takes no memory for data on its own.
        - **Object** — a real instance built from the class, with its own field values, living in memory.

        ```java
        class Student { String name; int marks; void study() { … } }
        Student a = new Student();  // object 1
        Student b = new Student();  // object 2, independent of a
        ```

        Analogy: the class is the house plan, objects are the houses built from it.
        """,
    ),
    concept(
        "oop-encapsulation-vs-abstraction", "Encapsulation vs abstraction",
        "How are encapsulation and abstraction different? They sound similar.",
        """
        - **Abstraction** — *what* to show: expose only the essential operations and hide complexity. It's
          about **design** (interfaces, abstract classes). Example: `List.add()` — you don't care if it's an
          array or a linked list.
        - **Encapsulation** — *how* to protect: bundle data with its methods and restrict direct access
          (`private` fields, getters/setters with checks). It's about **implementation**.

        One line: abstraction hides complexity, encapsulation hides data. Encapsulation is one of the ways
        abstraction is achieved.
        """,
    ),
    concept(
        "oop-constructors", "Types of constructors",
        "What is a constructor? Explain default, parameterised and copy constructors and constructor chaining.",
        """
        A **constructor** runs when an object is created and sets up its initial state. It has the class's
        name and no return type.

        - **Default** — no parameters; the compiler adds one if you write none.
        - **Parameterised** — takes values: `new Student("Asha", 90)`.
        - **Copy** — builds a new object from an existing one (built-in in C++; in Java you write it yourself).
        - **Chaining** — one constructor calls another: `this(...)` (same class) or `super(...)` (parent),
          to avoid duplicating setup code. The parent's constructor always runs first.
        """,
    ),
    concept(
        "oop-inheritance-types", "Types of inheritance",
        "What types of inheritance exist? Which ones does Java support with classes?",
        """
        - **Single** — B extends A.
        - **Multilevel** — C extends B extends A.
        - **Hierarchical** — B and C both extend A.
        - **Multiple** — C extends both A and B.
        - **Hybrid** — a mix of the above.

        Java classes support single, multilevel and hierarchical; **multiple inheritance only through
        interfaces** (to avoid the diamond problem). C++ supports all of them (with virtual inheritance for
        the diamond).
        """,
    ),
    concept(
        "oop-access-modifiers", "Access modifiers",
        "Explain the access modifiers in Java (or C++) and why they matter.",
        """
        | Modifier | Class | Package | Subclass | Everywhere |
        |---|---|---|---|---|
        | `private` | ✓ | | | |
        | default (none) | ✓ | ✓ | | |
        | `protected` | ✓ | ✓ | ✓ | |
        | `public` | ✓ | ✓ | ✓ | ✓ |

        They enforce **encapsulation**: keep fields private and expose a small public API, so you can change
        the internals without breaking callers. (C++ has `private`, `protected`, `public` and no package level.)
        """,
    ),
    concept(
        "oop-static-vs-instance", "Static vs instance members",
        "What is the difference between static and instance variables and methods?",
        """
        - **Instance members** belong to each object: every `Student` has its own `name`. Instance methods
          can use `this`.
        - **Static members** belong to the **class**, shared by all objects: e.g. `static int count` to count
          students created. Static methods are called on the class (`Math.sqrt(4)`) and can't use instance
          fields or `this` directly.

        Use static for things that don't depend on any one object: constants, counters, utility functions.
        """,
    ),
    concept(
        "oop-association-aggregation-composition", "Association, aggregation and composition",
        "Explain association, aggregation and composition with examples.",
        """
        All three are "uses / has" relationships, getting stronger:

        - **Association** — objects know each other, no ownership: a `Teacher` and a `Student`.
        - **Aggregation** — a *has-a* where the part can live on its own: a `Department` has `Professors`;
          if the department closes, the professors still exist.
        - **Composition** — a strong *has-a* where the part dies with the whole: a `House` has `Rooms`;
          destroy the house and its rooms go too.

        "Prefer composition over inheritance" — combine objects instead of building deep class hierarchies.
        """,
    ),
    concept(
        "oop-polymorphism-types", "Compile-time vs run-time polymorphism",
        "Explain the two kinds of polymorphism with code examples.",
        """
        **Polymorphism** = one interface, many forms.

        - **Compile-time (static)** — **overloading**: same method name, different parameters. The compiler picks.
          ```java
          int add(int a, int b) { … }
          double add(double a, double b) { … }
          ```
        - **Run-time (dynamic)** — **overriding**: a subclass redefines a parent method; the call is decided by
          the object's real type.
          ```java
          Shape s = new Circle();
          s.area();   // Circle's area(), chosen at run time
          ```

        Run-time polymorphism is what lets code work with new subclasses without changing.
        """,
    ),
    concept(
        "oop-dynamic-dispatch", "How dynamic dispatch works",
        "How does a language decide at run time which overridden method to call? Explain the vtable.",
        """
        For classes with virtual methods, the compiler builds one **vtable** per class: a table of pointers
        to that class's implementation of each virtual method. Every object stores a hidden pointer (**vptr**)
        to its class's vtable.

        A call `shape->area()` becomes: follow the object's vptr → look up the `area` slot → call that
        function. A `Circle` object's vptr points at `Circle`'s vtable, so `Circle::area` runs.

        Cost: one extra pointer per object and an indirect call (which can't be inlined easily).
        """,
        "medium",
    ),
    concept(
        "oop-immutable-class", "Making a class immutable",
        "How do you make a class immutable in Java, and why would you?",
        """
        Steps:

        1. Make the class `final` (no subclass can add mutable state).
        2. Make all fields `private final`.
        3. Set everything in the constructor; provide **no setters**.
        4. For mutable fields (lists, dates), make **defensive copies** in the constructor and getters.
        5. Return a new object from "modifying" methods (like `String.toUpperCase()`).

        Why: immutable objects are **thread-safe** without locks, safe to share and cache, and safe as
        `HashMap` keys. `String` and `Integer` are immutable.
        """,
        "medium",
    ),
    concept(
        "oop-equals-hashcode", "equals() and hashCode()",
        "Why must you override hashCode() whenever you override equals() in Java?",
        """
        The contract: if `a.equals(b)` is true, then `a.hashCode() == b.hashCode()` must be true.

        `HashMap` and `HashSet` first use the **hash code** to pick a bucket, then `equals` inside it. If two
        "equal" objects have different hash codes, they land in different buckets: `set.contains(copy)`
        returns false, and duplicates get stored.

        So override both, using the **same fields** — e.g. `Objects.equals(id, other.id)` and
        `Objects.hash(id)`. (Unequal objects may share a hash code; that's just a collision.)
        """,
        "medium",
    ),
    concept(
        "oop-exceptions", "Checked vs unchecked exceptions",
        "Explain exception handling and the difference between checked and unchecked exceptions in Java.",
        """
        Exceptions separate error handling from normal logic: `try` runs code, `catch` handles a specific
        failure, `finally` always runs (closing resources — or use try-with-resources).

        - **Checked** (`IOException`, `SQLException`) — the compiler forces you to catch them or declare
          `throws`. For recoverable conditions outside your control.
        - **Unchecked** (`RuntimeException`: `NullPointerException`, `IllegalArgumentException`) — not forced;
          usually programming bugs.
        - **Errors** (`OutOfMemoryError`) — serious problems you normally don't catch.

        Catch specific exceptions, never swallow them silently.
        """,
    ),
    concept(
        "oop-thread-safe-singleton", "Thread-safe singleton",
        "How do you write a thread-safe singleton in Java?",
        """
        The naive lazy version (`if (instance == null) instance = new X();`) can create two instances when two
        threads check at once. Safe options:

        - **Eager**: `private static final X INSTANCE = new X();` — the JVM initialises it safely when the class loads.
        - **Holder idiom** (lazy and lock-free): a nested `static class Holder { static final X I = new X(); }`;
          `getInstance()` returns `Holder.I`.
        - **Double-checked locking**: a `volatile` field, check, `synchronized` block, check again.
        - **Enum**: `enum X { INSTANCE; }` — also safe against serialization and reflection.
        """,
        "medium",
    ),
    concept(
        "oop-vs-procedural", "OOP vs procedural programming",
        "How does object-oriented programming differ from procedural programming?",
        """
        - **Procedural** (C) — the program is a sequence of **functions** acting on data that's passed around
          or global. Simple and fast for small programs, but data and the code that changes it drift apart.
        - **Object-oriented** (Java, C++, Python) — the program is a set of **objects** that bundle data with
          behaviour. Encapsulation, inheritance and polymorphism make large programs easier to organise,
          reuse and extend.

        Example: procedural `withdraw(account, amount)` vs OOP `account.withdraw(amount)`, where the account
        guards its own balance.
        """,
    ),
    concept(
        "oop-garbage-collection", "Garbage collection",
        "What is garbage collection, and when does an object become eligible for it?",
        """
        **Garbage collection** automatically frees memory of objects the program can no longer reach, so you
        don't call `free`/`delete` (Java, Python, C#, JavaScript).

        An object is eligible when **no live reference** reaches it from the roots (local variables, static
        fields, active threads) — e.g. after `obj = null`, or when it was only referenced inside a method that
        returned. Objects referencing only each other in a cycle are still collected.

        Most JVM collectors are **generational**: new objects are collected often and cheaply, survivors are
        promoted. Memory leaks are still possible if you keep references you don't need (e.g. in a static map).
        """,
    ),
]
