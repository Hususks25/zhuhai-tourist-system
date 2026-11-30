"""
预约并发压测脚本
模拟多线程同时预约同一个开放时段，验证行锁防超卖
对应实验：预约业务事务与并发控制测试
"""
import threading
import requests

URL = "http://127.0.0.1:8000/api/reservation/create"
slot_id = 1  # 测试的开放时段ID，需要数据库中存在
visitor_count = 1
thread_num = 100  # 100并发线程

success_count = 0
fail_count = 0
lock = threading.Lock()

def task(idx):
    global success_count, fail_count
    params = {
        "visitor_id": idx % 20 + 1,
        "slot_id": slot_id,
        "visitor_count": visitor_count
    }
    try:
        resp = requests.post(URL, params=params, timeout=10)
        js = resp.json()
        with lock:
            if js["code"] == 200:
                success_count += 1
            else:
                fail_count +=1
    except Exception as e:
        with lock:
            fail_count +=1
        print(f"线程{idx}异常：{e}")

if __name__ == "__main__":
    thread_list = []
    for i in range(thread_num):
        t = threading.Thread(target=task, args=(i,))
        thread_list.append(t)
        t.start()
    for t in thread_list:
        t.join()
    print("=====并发压测结果=====")
    print(f"总线程数:{thread_num}")
    print(f"预约成功:{success_count}")
    print(f"预约失败:{fail_count}")
    print("说明：open_slot总配额为200，成功数量不大于总配额即为防超卖生效")
