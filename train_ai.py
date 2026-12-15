# Huan luyen cay quyet dinh (chay tren laptop, khong can cai them thu vien)
# Dau vao: nhiet do, nhip tim. Dau ra: 0 on dinh, 1 can theo doi, 2 nguy co cao
# LUU Y: du lieu TU TAO theo nguong tu dat, chi de minh hoa do an
import random

def gan_nhan(t, hr):
    diem_t = 2 if (t >= 38.5 or t < 35) else 1 if (t >= 37.5 or t < 36) else 0
    diem_hr = 2 if (hr > 120 or hr < 50) else 1 if (hr > 100 or hr < 60) else 0
    tong = diem_t + diem_hr
    return 0 if tong == 0 else 1 if tong == 1 else 2

def tao_du_lieu(n):
    d = []
    for _ in range(n):
        t = round(random.uniform(34.5, 40.5), 1)
        hr = random.randint(40, 160)
        d.append((t, hr, gan_nhan(t, hr)))
    return d

def gini(d):
    if not d:
        return 0
    return 1 - sum((sum(x[2] == k for x in d) / len(d)) ** 2 for k in (0, 1, 2))

def dung_cay(d, sau=0):
    nhan = [x[2] for x in d]
    da_so = max((0, 1, 2), key=nhan.count)
    if sau == 8 or len(d) < 10 or gini(d) == 0:
        return da_so
    tot = None
    for cot in (0, 1):
        gt = sorted({x[cot] for x in d})
        for a, b in zip(gt, gt[1:]):
            nguong = round((a + b) / 2, 2)
            trai = [x for x in d if x[cot] <= nguong]
            phai = [x for x in d if x[cot] > nguong]
            diem = (len(trai) * gini(trai) + len(phai) * gini(phai)) / len(d)
            if tot is None or diem < tot[0]:
                tot = (diem, cot, nguong, trai, phai)
    _, cot, nguong, trai, phai = tot
    l, r = dung_cay(trai, sau + 1), dung_cay(phai, sau + 1)
    return l if l == r else (cot, nguong, l, r)

def du_doan(cay, t, hr):
    while isinstance(cay, tuple):
        cot, nguong, l, r = cay
        cay = l if (t, hr)[cot] <= nguong else r
    return cay

def xuat(cay, thut="    "):
    if not isinstance(cay, tuple):
        return thut + "return %d, b\n" % cay
    cot, nguong, l, r = cay
    bien, ten, dv = (("t", "Nhiệt độ", "°C"), ("hr", "Nhịp tim", "lần/phút"))[cot]
    def buoc(dau):
        return thut + '    b.append("%s {} %s %s %s".format(%s))\n' % (ten, dau, nguong, dv, bien)
    return (thut + "if %s <= %s:\n" % (bien, nguong) + buoc("≤") + xuat(l, thut + "    ")
            + thut + "else:\n" + buoc(">") + xuat(r, thut + "    "))

random.seed(1)
hoc, thu = tao_du_lieu(3000), tao_du_lieu(1000)
print("Dang huan luyen, doi mot chut...")
cay = dung_cay(hoc)
dung = sum(du_doan(cay, t, hr) == y for t, hr, y in thu)
print("Do chinh xac tren 1000 mau kiem tra: %.1f%%" % (dung / 10))
with open("ai_model.py", "w") as f:
    f.write("# Sinh tu dong boi train_ai.py\ndef du_doan(t, hr):\n    b = []\n" + xuat(cay))
print("Da tao file ai_model.py")