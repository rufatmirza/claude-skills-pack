# Smell baseline

Twelve code smells from chapter 3 of Martin Fowler's *Refactoring*. They apply even when a repo documents no standards. Two rules bind them:

- **The repo overrides.** A documented repo standard always wins. Where it allows something a smell would flag, drop the smell.
- **Always a judgement call.** Report each one as "possible <smell>", never as a hard violation. Skip anything a linter or formatter already enforces.

Each line reads: what it is → how to fix it.

- **Mysterious Name**: a function, variable or type whose name doesn't say what it does or holds. → Rename it. If no honest name comes, the design is murky.
- **Duplicated Code**: the same logic shape appears in more than one hunk or file of the change. → Extract the shared shape and call it from both places.
- **Feature Envy**: a method that reaches into another object's data more than its own. → Move the method onto the data it envies.
- **Data Clumps**: the same few fields or parameters keep travelling together. → Bundle them into one type and pass that.
- **Primitive Obsession**: a string or number standing in for a domain concept that deserves its own type. → Give the concept its own small type.
- **Repeated Switches**: the same `switch` or `if` cascade on the same type shows up in several places. → Replace it with polymorphism, or one map both places share.
- **Shotgun Surgery**: one logical change forces scattered edits across many files. → Gather what changes together into one module.
- **Divergent Change**: one file or module is edited for several unrelated reasons. → Split it so each module changes for one reason.
- **Speculative Generality**: abstractions, parameters or hooks added for needs the spec doesn't have. → Delete it and inline back until a real need shows up.
- **Message Chains**: long `a.b().c().d()` navigation the caller shouldn't depend on. → Hide the walk behind one method on the first object.
- **Middle Man**: a class or function that mostly just passes calls on. → Cut it and call the real target directly.
- **Refused Bequest**: a subclass or implementer that ignores or overrides most of what it inherits. → Drop the inheritance and use composition.
