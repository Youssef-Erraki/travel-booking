import sys
from db import ping

try:
    ping()
except Exception as e:
    print("MongoDB injoignable :", e)
    sys.exit(1)
print("MongoDB OK")
