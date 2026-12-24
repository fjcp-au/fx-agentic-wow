---
name: code-refactoring
description: "Use when asked to refactor, simplify or extract a function, or when code is too big or too complex."
---


# 'Code refactoring' skill

**Use when:** the user says "function too big", "refactor this", "simplify this code", "extract function" or "this is too complex", or needs code restructuring. Code refactoring workflows including function decomposition, abstraction improvements, and code simplification.


## When to use

- User says "this function is too big" or similar
- Code is too complex or difficult to understand
- Request to refactor, simplify, or restructure code
- Need to extract functions or improve abstraction
- Code duplication needs to be eliminated


## Refactoring patterns


### Function decomposition

**Trigger**: "This function is too big" or similar feedback

**Process**: Split the function into multiple smaller functions, all at a similar level of abstraction.

**Guidelines**:
1. Identify logical sections within the large function
2. Extract each section into a well-named helper function
3. Ensure all extracted functions operate at the same abstraction level
4. Keep the original function as a high-level orchestrator
5. Use descriptive names that clearly indicate each function's purpose

**Example**:

Before:
```python
def process_data(data):
    # Parse input (10 lines)
    # Validate fields (15 lines)
    # Transform data (20 lines)
    # Save to database (12 lines)
    pass
```

After:
```python
def process_data(data):
    parsed      = parse_input     (data     )
    validated   = validate_fields (parsed   )
    transformed = transform_data  (validated)
    save_to_database(transformed)


def parse_input(data):
    ...


def validate_fields(parsed):
    ...


def transform_data(validated):
    ...


def save_to_database(transformed):
    ...
```
