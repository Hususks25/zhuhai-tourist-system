# stress_test_reservation.py
"""
珠海文旅 预约接口并发压测脚本
课程B类实验：验证事务 + FOR UPDATE行锁 防超卖
运行环境：backend项目根目录执行 python stress_test_reservation.py
依赖：pip install requests
"""
import threading
import requests

BASE_URL = "http://127.0.0.1:8000"
# ========== 修改这里为你数据库真实存在的数据 ==========
TEST_SLOT_ID = 5          # 选一个open_slot，把该slot的remaining_quota设置为 5（只有5个名额）
THREAD_COUNT = 9         # 9个并发线程去抢5个名额，预期最多5个预约成功
START_VISITOR_ID = 1    # 游客id从1开始，不能重复，每个线程使用不同visitor_id
VISITOR_COUNT_PER_REQ = 1 # 每次预约占1个名额
# =====================================================

success_cnt = 0
fail_cnt = 0
lock = threading.Lock()

def task(thread_no: int):
    global success_cnt, fail_cnt
    visitor_id = START_VISITOR_ID + thread_no
    url = f"{BASE_URL}/api/reservation/create"
    params = {
        "visitor_id": visitor_id,
        "slot_id": TEST_SLOT_ID,
        "visitor_count": VISITOR_COUNT_PER_REQ
    }
    try:
        resp = requests.post(url, params=params, timeout=8)
        data = resp.json()
        with lock:
            if data["code"] == 200:
                success_cnt +=1
                print(f"✅线程{thread_no} 预约成功，预约单号：{data['data']['reservation_no']}")
            else:
                fail_cnt +=1
                print(f"❌线程{thread_no} 预约失败 msg:{data['message']}")
    except Exception as e:
        with lock:
            fail_cnt +=1
            print(f"⚠️线程{thread_no}请求异常:{str(e)}")


if __name__ == "__main__":
    print(f"=====并发压测开始 slot_id={TEST_SLOT_ID},总线程{THREAD_COUNT},slot可预约名额=5 =====")
    thread_list = []
    for i in range(THREAD_COUNT):
        t = threading.Thread(target=task,args=(i,))
        thread_list.append(t)
        t.start()

    for t in thread_list:
        t.join()

    print("\n=====压测统计结果 =====")
    print(f"成功预约数量：{success_cnt}")
    print(f"失败预约数量：{fail_cnt}")
    print(f"总请求数：{success_cnt + fail_cnt}")
    print("\n【实验结论判断】")
if success_cnt == 0:
    print("❌ 全部请求失败！请检查slot_id是否存在、时段是否开放，没有进入抢名额逻辑，锁未验证！")
elif success_cnt <=5:
    print(f"✅结果符合预期！防超卖生效，成功{success_cnt}个，没有超过slot名额5，行锁+事务生效")
else:
    print("❌异常！出现超卖，成功数大于slot名额，锁机制失效，需要检查代码FOR UPDATE行锁与事务")

