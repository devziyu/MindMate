# base.py API Documentation

**Version:** 1.0.0
**Generated:** 2026-03-02 13:22:39

---

## Table of Contents

- [base](#base)

## base

**File:** `E:\Coding\DocAdmain\MindMate\agents\core\base.py`

### Functions

#### `workflow_node()`

**Line:** 273
**Parameters:** `name`
**Returns:** `Callable`
**Description:**
```
Decorator factory for creating workflow nodes.

Usage:
    @workflow_node("my_node")
    async def my_node_function(state: State) -> State:
        ...

Args:
    name: Node name for logging

Returns:
    Decorator function
```

#### `conditional_edge()`

**Line:** 312
**Parameters:** `condition_func`
**Returns:** `ConditionalEdge`
**Description:**
```
Create a conditional edge for workflow routing.

Usage:
    @conditional_edge
    def route_function(state: State) -> str:
        if state.get("error"):
            return "error_handler"
        return "next_node"

Args:
    condition_func: Function that takes state and returns target node name

Returns:
    ConditionalEdge instance
```

#### `__init__()`

**Line:** 45
**Parameters:** `self, agent_id, name, description, agent_type, version`
**Description:**
```
Initialize the base agent.

Args:
    agent_id: Unique identifier for the agent
    name: Human-readable name
    description: What this agent does
    agent_type: Type classification
    version: Agent version
```

#### `build_graph()`

**Line:** 75
**Parameters:** `self`
**Returns:** `StateGraph`
**Description:**
```
Build the LangGraph workflow for this agent.

Returns:
    Compiled StateGraph ready for execution
```

#### `get_initial_state()`

**Line:** 85
**Parameters:** `self`
**Returns:** `Dict[str, Any]`
**Description:**
```
Get the initial state for the agent workflow.

Returns:
    Initial state dictionary
```

#### `register_callback()`

**Line:** 94
**Parameters:** `self, callback`
**Returns:** `None`
**Description:**
```
Register a callback function for agent events.

Args:
    callback: Function to call on agent events
```

#### `_notify_callbacks()`

**Line:** 103
**Parameters:** `self, event, data`
**Returns:** `None`
**Description:**
```
Notify all registered callbacks of an event.
```

#### `get_info()`

**Line:** 202
**Parameters:** `self`
**Returns:** `Dict[str, Any]`
**Description:**
```
Get agent information.

Returns:
    Dictionary with agent metadata
```

#### `reset()`

**Line:** 219
**Parameters:** `self`
**Returns:** `None`
**Description:**
```
Reset agent state to idle.
```

#### `__repr__()`

**Line:** 224
**Parameters:** `self`
**Returns:** `str`
*⚠️ Missing documentation*

#### `__init__()`

**Line:** 235
**Parameters:** `self, name`
**Description:**
```
Initialize the workflow node wrapper.

Args:
    name: Node name for logging
```

#### `__call__()`

**Line:** 244
**Parameters:** `self, func`
**Returns:** `Callable`
**Description:**
```
Wrap the function with error handling and logging.

Args:
    func: The node function to wrap

Returns:
    Wrapped function
```

#### `__init__()`

**Line:** 298
**Parameters:** `self, condition_func`
**Description:**
```
Initialize the conditional edge.

Args:
    condition_func: Function that takes state and returns target node name
```

#### `__call__()`

**Line:** 307
**Parameters:** `self, state`
**Returns:** `str`
**Description:**
```
Evaluate the condition and return target node.
```

### Classes

#### `AgentStatus`

**Line:** 21
**Inherits from:** `Enum`
**Description:**
```
Agent execution status.
```

#### `AgentType`

**Line:** 30
**Inherits from:** `Enum`
**Description:**
```
Agent type classification.
```

#### `BaseAgent`

**Line:** 38
**Inherits from:** `ABC`
**Description:**
```
Abstract base class for all agents.

All agents must inherit from this class and implement the required methods.
```
**Methods:**

- `__init__(self, agent_id, name, description, agent_type, version)` (Line 45)
  - Initialize the base agent.

Args:
    agent_id: Unique identifier for the agent
...
- `build_graph(self)` (Line 75)
  - Build the LangGraph workflow for this agent.

Returns:
    Compiled StateGraph r...
- `get_initial_state(self)` (Line 85)
  - Get the initial state for the agent workflow.

Returns:
    Initial state dictio...
- `register_callback(self, callback)` (Line 94)
  - Register a callback function for agent events.

Args:
    callback: Function to ...
- `_notify_callbacks(self, event, data)` (Line 103)
  - Notify all registered callbacks of an event....
- `get_info(self)` (Line 202)
  - Get agent information.

Returns:
    Dictionary with agent metadata...
- `reset(self)` (Line 219)
  - Reset agent state to idle....
- `__repr__(self)` (Line 224)
  - *⚠️ Missing documentation*

#### `WorkflowNode`

**Line:** 228
**Description:**
```
Decorator and wrapper for LangGraph workflow nodes.

Provides consistent error handling and logging for all nodes.
```
**Methods:**

- `__init__(self, name)` (Line 235)
  - Initialize the workflow node wrapper.

Args:
    name: Node name for logging...
- `__call__(self, func)` (Line 244)
  - Wrap the function with error handling and logging.

Args:
    func: The node fun...

#### `ConditionalEdge`

**Line:** 291
**Description:**
```
Conditional edge for LangGraph workflows.

Provides a way to route between nodes based on state conditions.
```
**Methods:**

- `__init__(self, condition_func)` (Line 298)
  - Initialize the conditional edge.

Args:
    condition_func: Function that takes ...
- `__call__(self, state)` (Line 307)
  - Evaluate the condition and return target node....

---
