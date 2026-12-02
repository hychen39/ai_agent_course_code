
# Message State 
from langgraph.graph import MessagesState

class State(MessagesState):
    """State schema for the graph."""
    pass

# Tool function 

import calendar
from datetime import datetime, date
from langchain_core.tools import tool

@tool
def get_last_day_weekday(date_str, date_format="%Y-%m-%d") -> tuple[str, str]:
    """
    輸入特定日期字串，回傳該月份最後一天的：
    1. 日期字串
    2. 週天的名字（中文名稱）

    date_str: 輸入的日期字串，例如 "2024-02-15"
    date_format: 日期字串的格式，預設為 "%Y-%m-%d"

    return: (last_date_str, weekday_name)

    """
    # 1. 將字串解析為 datetime 物件
    dt = datetime.strptime(date_str, date_format)
    
    # 2. 取得該年該月的最後一天日期（總天數）
    # calendar.monthrange 會自動處理閏年
    _, last_day = calendar.monthrange(dt.year, dt.month)
    
    # 3. 建立該月最後一天的 date 物件
    last_date = dt.replace(day=last_day).date()
    
    # 4. 取得星期幾 (0=星期一, 1=星期二, ..., 6=星期日)
    weekday_num = last_date.weekday()
    
    # 轉換成中文
    weekdays_zh = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
    weekday_name = weekdays_zh[weekday_num]
    
    return last_date.isoformat(), weekday_name

@tool
def get_today_date() -> str:
    """回傳今天的日期，格式為 YYYY-MM-DD
    
    Returns:
        str: 今天的日期，格式為 YYYY-MM-DD
    """
    today = date.today().isoformat()
    return today

# 取得今天的日期的週天的名字（中文名稱）
@tool
def get_weekday_name(date_str: str) -> str:
    """回傳指定日期的星期名稱，格式為 YYYY-MM-DD
    
    Args:
        date_str (str): 指定的日期，格式為 YYYY-MM-DD

    Returns:
        str: 指定日期的星期名稱
    """
    date_obj = datetime.strptime(date_str, "%Y-%m-%d").date()
    weekday_index = date_obj.weekday()  # 0=Monday, 6=Sunday
    weekday_names = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
    return weekday_names[weekday_index]


## Node function

from langchain_openai import ChatOpenAI

tools = [get_last_day_weekday, get_today_date, get_weekday_name]

llm = ChatOpenAI(name="gpt-5-nano", temperature=0)
# a callable object that support the invoke method
llm_with_tools = llm.bind_tools(tools)

def llm_node_fun(state: State) -> State:
    """
    Node function that invokes the LLM with bound tools.
    It takes the current state, invokes the LLM, and returns the updated state.
    """
    message = state.get("messages", [])
    result = llm_with_tools.invoke(message) # return AIMessage 
    # Return the new message list. The reducer will handle appending it to the existing messages in the state.
    return {"messages": [result]} 

## Tool Node
from langgraph.prebuilt import ToolNode
tool_node_obj = ToolNode(tools)

# Construct the graph 

from langgraph.graph import START, END, StateGraph
from IPython.display import display, Image
from langgraph.prebuilt import tools_condition

builder = StateGraph(State)

# Register the nodes
builder.add_node("node_1", llm_node_fun)
builder.add_node("node_2", tool_node_obj)

# Connect the nodes with edges
builder.add_edge(START, "node_1")
# builder.add_conditional_edges("node_1", decide_next_node, path_map={"tools_node": "node_2", "end_node": END})
# 使用內建的 tools_condition utility function來決定是否要進入 tools_node
builder.add_conditional_edges("node_1", tools_condition, path_map={"tools": "node_2", "__end__": END})
# loop back to node_1 after node_2, so the ToolMessage in node_2 can be processed by the LLM in node_1
builder.add_edge("node_2", "node_1")

# Compile the graph with the InMemorySaver

from langgraph.checkpoint.memory import InMemorySaver
memorySaver = InMemorySaver()
# react_agent = builder.compile(checkpointer=memorySaver)
react_agent = builder.compile()


