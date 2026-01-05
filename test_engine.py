from engine.loader import check_engine

if check_engine():
    print("TEST PASS: Engine loaded")
else:
    print("TEST FAIL: Engine failed to load")
