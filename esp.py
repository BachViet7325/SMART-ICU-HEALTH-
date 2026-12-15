# Smart ICU Health v2
# ESP32 + MLX90614 (22/21) + MAX30102 (18/19) + OLED (4/25) + coi (14)
from machine import Pin, SoftI2C, PWM
import network, socket, time, json, gc

# ================= CAU HINH =================
WIFI_TEN, WIFI_PASS = "8_1", "654321011"
COI_THU_DONG = False                 # True neu coi chi keu khi phat am (PWM)
SOT_NHE, SOT_CAO = 37.5, 38.5        # do C
TIM_THAP, TIM_CAO = 50, 120          # lan/phut
HIEU_CHUAN_NHIET = 0.0               # cong them vao nhiet do do duoc
TEP = "lichsu.json"

AI_WEB = ("Ổn định", "Cần theo dõi", "Nguy cơ cao")
AI_MH = ("On dinh", "Theo doi", "Nguy co cao")
AI_KHUYEN = ("Tiếp tục theo dõi định kỳ.",
             "Đo lại sau vài phút, báo nhân viên y tế nếu vẫn bất thường.",
             "Cần báo nhân viên y tế kiểm tra ngay.")

# ----- Mo hinh AI (cay quyet dinh, sinh boi train_ai.py) -----
def du_doan(t, hr):
    b = []
    if t <= 38.45:
        b.append("Nhiệt độ {} ≤ 38.45 °C".format(t))
        if hr <= 120.5:
            b.append("Nhịp tim {} ≤ 120.5 lần/phút".format(hr))
            if hr <= 49.5:
                b.append("Nhịp tim {} ≤ 49.5 lần/phút".format(hr))
                return 2, b
            else:
                b.append("Nhịp tim {} > 49.5 lần/phút".format(hr))
                if t <= 34.95:
                    b.append("Nhiệt độ {} ≤ 34.95 °C".format(t))
                    return 2, b
                else:
                    b.append("Nhiệt độ {} > 34.95 °C".format(t))
                    if hr <= 101.5:
                        b.append("Nhịp tim {} ≤ 101.5 lần/phút".format(hr))
                        if t <= 35.95:
                            b.append("Nhiệt độ {} ≤ 35.95 °C".format(t))
                            if hr <= 59.5:
                                b.append("Nhịp tim {} ≤ 59.5 lần/phút".format(hr))
                                return 2, b
                            else:
                                b.append("Nhịp tim {} > 59.5 lần/phút".format(hr))
                                if hr <= 100.5:
                                    b.append("Nhịp tim {} ≤ 100.5 lần/phút".format(hr))
                                    return 1, b
                                else:
                                    b.append("Nhịp tim {} > 100.5 lần/phút".format(hr))
                                    return 2, b
                        else:
                            b.append("Nhiệt độ {} > 35.95 °C".format(t))
                            if t <= 37.45:
                                b.append("Nhiệt độ {} ≤ 37.45 °C".format(t))
                                if hr <= 59.5:
                                    b.append("Nhịp tim {} ≤ 59.5 lần/phút".format(hr))
                                    return 1, b
                                else:
                                    b.append("Nhịp tim {} > 59.5 lần/phút".format(hr))
                                    return 0, b
                            else:
                                b.append("Nhiệt độ {} > 37.45 °C".format(t))
                                if hr <= 59.0:
                                    b.append("Nhịp tim {} ≤ 59.0 lần/phút".format(hr))
                                    return 2, b
                                else:
                                    b.append("Nhịp tim {} > 59.0 lần/phút".format(hr))
                                    return 1, b
                    else:
                        b.append("Nhịp tim {} > 101.5 lần/phút".format(hr))
                        if t <= 35.95:
                            b.append("Nhiệt độ {} ≤ 35.95 °C".format(t))
                            return 2, b
                        else:
                            b.append("Nhiệt độ {} > 35.95 °C".format(t))
                            if t <= 37.45:
                                b.append("Nhiệt độ {} ≤ 37.45 °C".format(t))
                                return 1, b
                            else:
                                b.append("Nhiệt độ {} > 37.45 °C".format(t))
                                return 2, b
        else:
            b.append("Nhịp tim {} > 120.5 lần/phút".format(hr))
            return 2, b
    else:
        b.append("Nhiệt độ {} > 38.45 °C".format(t))
        return 2, b


# ================= CAM BIEN NHIP TIM =================
class NhipTim:
    """MAX30102, 50 mau/giay. Tinh nhip bang tu tuong quan tren cua so 6 giay."""
    DC_I2C = 0x57

    def __init__(self, i2c):
        self.i2c = i2c
        self.ok = False
        self.ir = 0
        self.xoa()

    def xoa(self):
        self.co_tay = False
        self.dc = 0
        self.bo = 0                   # so mau bo qua luc moi dat tay
        self.loc = [0, 0, 0, 0]
        self.song = []
        self.uoc = []
        self.kem = 0
        self.bpm = None
        self.chat_luong = 0

    def ghi(self, reg, val):
        self.i2c.writeto_mem(self.DC_I2C, reg, bytes([val]))

    def khoi_dong(self):
        try:
            self.ghi(0x09, 0x40)      # reset
            time.sleep_ms(50)
            self.dong = 0x24          # dong LED hong ngoai
            for reg, val in ((0x08, 0x50), (0x09, 0x03), (0x0A, 0x2B),
                             (0x0C, 0x1F), (0x0D, self.dong),
                             (0x04, 0), (0x05, 0), (0x06, 0)):
                self.ghi(reg, val)
            self.ok = True
        except OSError:
            self.ok = False

    def doc(self):
        if not self.ok:
            self.khoi_dong()
            return
        try:
            w, tran, r = self.i2c.readfrom_mem(self.DC_I2C, 0x04, 3)
            so = 32 if tran else (w - r) & 0x1F
            if so:
                d = self.i2c.readfrom_mem(self.DC_I2C, 0x07, so * 6)
                for j in range(3, so * 6, 6):
                    self.them(((d[j] << 16) | (d[j+1] << 8) | d[j+2]) & 0x3FFFF)
            if self.ir > 250000 and self.dong > 0x08:     # tin hieu bao hoa
                self.dong -= 4
                self.ghi(0x0D, self.dong)
                self.xoa()
        except OSError:
            self.ok = False
            self.xoa()

    def them(self, ir):
        self.ir = ir
        if ir < (30000 if self.co_tay else 50000):        # khong co ngon tay
            if self.co_tay:
                self.xoa()
            return
        if not self.co_tay:
            self.co_tay, self.dc, self.bo = True, ir, 50
        self.dc += (ir - self.dc) * 0.05                  # loai thanh phan 1 chieu
        self.loc.pop(0)
        self.loc.append(self.dc - ir)                     # lam muot
        if self.bo:
            self.bo -= 1
            return
        self.song.append(sum(self.loc) / 4)
        if len(self.song) > 300:
            del self.song[0]

    def tinh(self):
        """Goi moi giay mot lan."""
        n = len(self.song)
        if n < 200:
            return
        tb = sum(self.song) / n
        x = [v - tb for v in self.song]
        bp = [0.0]
        for v in x:
            bp.append(bp[-1] + v * v)
        if bp[n] / n < 400:                               # song qua yeu
            return self.tin_hieu_kem()
        r = {}
        for k in range(15, 79):                           # 40 den 180 lan/phut
            s = 0.0
            for i in range(n - k):
                s += x[i] * x[i + k]
            m = (bp[n - k] * (bp[n] - bp[k])) ** 0.5
            r[k] = s / m if m else 0
        dinh = [k for k in range(16, 78) if r[k] >= r[k - 1] and r[k] > r[k + 1]]
        if not dinh:
            return self.tin_hieu_kem()
        cao = max(r[k] for k in dinh)
        self.chat_luong = max(0, min(100, int(cao * 100)))
        if cao < 0.5:
            return self.tin_hieu_kem()
        k = next(k for k in dinh if r[k] >= cao * 0.85)   # chu ky ngan nhat
        a, b, c = r[k - 1], r[k], r[k + 1]
        mau = a - 2 * b + c
        lech = 0.5 * (a - c) / mau if mau else 0          # noi suy parabol
        self.kem = 0
        self.uoc = (self.uoc + [3000 / (k + lech)])[-5:]
        if len(self.uoc) >= 3:
            giua = sorted(self.uoc[-3:])[1]
            if all(abs(u - giua) < giua * 0.08 for u in self.uoc[-3:]):
                self.bpm = int(sorted(self.uoc)[len(self.uoc) // 2] + 0.5)

    def tin_hieu_kem(self):
        self.kem += 1
        if self.kem >= 4:
            self.uoc = []
            self.bpm = None


# ================= NHIET DO =================
class NhietKe:
    def __init__(self, i2c):
        self.i2c = i2c
        self.mau = []
        self.t = None

    def doc(self):
        try:
            d = self.i2c.readfrom_mem(0x5A, 0x07, 3)
            if d[1] & 0x80:
                raise OSError
            v = (d[0] | d[1] << 8) * 0.02 - 273.15 + HIEU_CHUAN_NHIET
            self.mau = (self.mau + [v])[-5:]
            self.t = round(sorted(self.mau)[len(self.mau) // 2], 1)   # loc trung vi
        except OSError:
            self.mau, self.t = [], None


# ================= DANH GIA =================
def danh_gia(t, bpm):
    """(chu cho web, chu cho man hinh, muc 0/1/2)"""
    if t is not None and t >= SOT_CAO:
        return "SỐT CAO", "SOT CAO", 2
    if bpm is not None and (bpm > TIM_CAO or bpm < TIM_THAP):
        return "NHỊP TIM BẤT THƯỜNG", "TIM BAT THUONG", 2
    if t is None:
        return "LỖI CẢM BIẾN NHIỆT", "LOI CB NHIET", 1
    if t >= SOT_NHE:
        return "SỐT NHẸ", "SOT NHE", 1
    if t < 36:
        return "THÂN NHIỆT THẤP", "NHIET THAP", 1
    return "BÌNH THƯỜNG", "BINH THUONG", 0


def hoi_ai(t, bpm):
    """Tra ve (muc, cac buoc)."""
    if t is None or bpm is None:
        return None, []
    return du_doan(t, bpm)


# ================= COI =================
class Coi:
    def __init__(self, chan):
        self.pin = Pin(chan, Pin.OUT, value=0)
        self.pwm = None

    def bat(self, keu):
        if not COI_THU_DONG:
            self.pin.value(keu)
        elif keu and self.pwm is None:
            self.pwm = PWM(self.pin, freq=2000, duty=512)
        elif not keu and self.pwm is not None:
            self.pwm.deinit()
            self.pwm = None
            self.pin.init(Pin.OUT, value=0)


# ================= LICH SU =================
class LichSu:
    def __init__(self):
        self.ban = 0
        try:
            with open(TEP) as f:
                self.ds = json.load(f)
        except (OSError, ValueError):
            self.ds = []

    def ghi(self):
        self.ban += 1
        try:
            with open(TEP, "w") as f:
                json.dump(self.ds, f)
        except OSError:
            print("Khong luu duoc")

    def them(self, gio, t, bpm, tt, ai, kieu):
        self.ds.append({"gio": gio, "t": t, "bpm": bpm, "tt": tt,
                        "ai": None if ai is None else AI_WEB[ai], "kieu": kieu})
        del self.ds[:-50]
        self.ghi()

    def xoa(self):
        self.ds = []
        self.ghi()


# ================= MAN HINH =================
def mo_man_hinh():
    try:
        import ssd1306
        return ssd1306.SSD1306_I2C(128, 64, SoftI2C(scl=Pin(4), sda=Pin(25)))
    except Exception as e:
        print("Loi man hinh:", e)


def ve_man_hinh(oled, d, ip):
    if not oled:
        return
    if d["bpm"] is not None:
        tim = str(d["bpm"]) + " bpm"
    elif d["tay"]:
        tim = "dang do..."
    else:
        tim = "dat tay"
    try:
        oled.fill(0)
        oled.text("SMART ICU", 28, 0)
        oled.hline(0, 9, 128, 1)
        oled.text("Nhiet: " + ("--" if d["t"] is None else str(d["t"]) + " C"), 0, 13)
        oled.text("Tim: " + tim, 0, 24)
        oled.text(d["mh"][:16], 0, 35)
        oled.text("AI: " + ("--" if d["muc_ai"] is None else AI_MH[d["muc_ai"]]), 0, 45)
        oled.text(ip, 0, 56)
        oled.show()
    except OSError:
        pass


# ================= TRANG WEB =================
TRANG = """<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Smart ICU Health</title><style>
:root{--nen:#060b16;--the:#0f182bdd;--vien:#22314f;--mo:#8598bb;--xanh:#22d3ee}
*{box-sizing:border-box;margin:0}
body{font-family:system-ui,sans-serif;color:#eaf0ff;background:var(--nen) radial-gradient(circle at 20% 0,#14264a,transparent 55%) fixed;padding:16px}
main{max-width:1080px;margin:auto;display:grid;gap:14px;grid-template-columns:repeat(6,1fr)}
.the{grid-column:span 6;background:var(--the);border:1px solid var(--vien);border-radius:20px;padding:18px;box-shadow:0 10px 30px #0006;min-width:0}
header{grid-column:span 6;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px}
h1{font-size:22px}h1 i{color:#fb7185;font-style:normal}h2{font-size:14px;color:var(--mo);font-weight:600;margin-bottom:8px}
.mo{color:var(--mo);font-size:13px}.hang{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.nhan{padding:6px 12px;border-radius:99px;background:#17233d;font-size:13px}
#tt{text-align:center;font-size:24px;font-weight:800;letter-spacing:1px;background:#334155}
.m0{background:linear-gradient(90deg,#065f46,#10b981)!important}
.m1{background:linear-gradient(90deg,#92400e,#f59e0b)!important}
.m2{background:linear-gradient(90deg,#9f1239,#ef4444)!important;animation:nhay .9s infinite}
@keyframes nhay{50%{filter:brightness(1.4)}}
.so{font-size:60px;font-weight:800;line-height:1.1;font-variant-numeric:tabular-nums}
.so small{font-size:15px;color:var(--mo);font-weight:400;margin-left:6px}
#t{color:#fbbf24}#b{color:#fb7185}
#tim{display:inline-block;color:#fb7185}
.dap{animation:dap var(--nhip,1s) infinite}@keyframes dap{15%{transform:scale(1.45)}30%{transform:scale(1)}}
.thanh{height:7px;background:#1b2845;border-radius:9px;overflow:hidden;margin:10px 0 6px}
.thanh div{height:100%;width:0;background:var(--xanh);transition:width .4s}
canvas{width:100%;display:block}
#ai{font-size:28px;font-weight:800}
.muc{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin:10px 0}
.muc span{height:10px;border-radius:9px;background:#1b2845}
ol{padding-left:20px;font-size:13px;color:var(--mo);line-height:1.7}summary{cursor:pointer;font-size:13px;color:var(--xanh);margin-top:8px}
button,input{font:inherit;font-size:14px;border-radius:10px;padding:9px 14px;border:1px solid var(--vien);background:#17233d;color:#fff}
button{cursor:pointer;font-weight:600}button.chinh{background:#2563eb;border-color:#2563eb}
.cuon{overflow-x:auto;margin-top:10px}table{width:100%;border-collapse:collapse;font-size:13px;white-space:nowrap}
td,th{text-align:left;padding:9px 8px;border-bottom:1px solid var(--vien)}th{color:var(--mo)}
@media(min-width:760px){.nua{grid-column:span 3}.ba{grid-column:span 2}}
@media print{body{background:#fff;color:#000}.the{background:#fff;box-shadow:none}.an{display:none}}
</style></head><body><main>
<header><div><h1><i>&#10084;</i> Smart ICU Health</h1><div class="mo">Giám sát thân nhiệt và nhịp tim bệnh nhân</div></div>
<div class="hang an"><input id="ten" placeholder="Mã bệnh nhân" size="12"><button id="am">&#128263; Bật âm báo</button><span id="mang" class="nhan">Đang kết nối...</span><span id="dh" class="nhan"></span></div></header>
<div id="tt" class="the">--</div>
<section class="the ba"><h2>&#127777; THÂN NHIỆT</h2><div class="so"><span id="t">--</span><small>&deg;C</small></div><div id="ghit" class="mo">--</div></section>
<section class="the ba"><h2><span id="tim">&#10084;</span> NHỊP TIM</h2><div class="so"><span id="b">--</span><small>lần/phút</small></div><div class="thanh"><div id="cl"></div></div><div id="goi" class="mo">--</div></section>
<section class="the ba"><h2>&#129302; AI PHÂN LOẠI NGUY CƠ</h2><div id="ai">--</div><div class="muc"><span></span><span></span><span></span></div><div id="khuyen" class="mo">Chờ đủ nhiệt độ và nhịp tim</div><details><summary>Xem AI suy luận</summary><div id="moc" class="mo"></div><ol id="buoc"></ol></details></section>
<section class="the"><h2>SÓNG MẠCH TRỰC TIẾP</h2><canvas id="c" width="1000" height="180"></canvas></section>
<section class="the nua"><h2>XU HƯỚNG NHIỆT ĐỘ (2 phút)</h2><canvas id="ct" width="500" height="140"></canvas></section>
<section class="the nua"><h2>XU HƯỚNG NHỊP TIM (2 phút)</h2><canvas id="cb" width="500" height="140"></canvas></section>
<section class="the"><h2>LỊCH SỬ ĐO</h2><div class="hang an"><button class="chinh" id="luu">Lưu kết quả</button><button id="csv">Tải file Excel (CSV)</button><button id="in">In báo cáo</button><button id="xoa">Xóa hết</button></div>
<div class="cuon"><table><thead><tr><th>Thời gian</th><th>&deg;C</th><th>Nhịp tim</th><th>Đánh giá</th><th>AI</th><th>Cách lưu</th></tr></thead><tbody id="ls"></tbody></table></div></section>
<div class="the mo" style="text-align:center">Mô hình đồ án. Ngưỡng và AI chỉ để tham khảo, không dùng để chẩn đoán y tế.</div>
</main><script>
const q=i=>document.getElementById(i),MAU=['#10b981','#f59e0b','#ef4444'];
let ds=[],ban=-1,xt=[],xb=[],lan=0,ac=null,keu=0;
const h=x=>String(x).padStart(2,'0');
function gio(){const d=new Date();return h(d.getDate())+'/'+h(d.getMonth()+1)+'_'+h(d.getHours())+':'+h(d.getMinutes())+':'+h(d.getSeconds())}
function ve(id,a,mau,bien){const c=q(id),g=c.getContext('2d'),W=c.width,H=c.height;g.clearRect(0,0,W,H);
g.strokeStyle='#1b2845';g.lineWidth=1;for(let i=1;i<4;i++){g.beginPath();g.moveTo(0,i*H/4);g.lineTo(W,i*H/4);g.stroke()}
const s=a.filter(v=>v!==null);if(s.length<2)return;
let lo=Math.min(...s),hi=Math.max(...s);if(bien){lo-=bien;hi+=bien}const r=(hi-lo)||1;
g.strokeStyle=mau;g.lineWidth=3;g.lineJoin='round';g.beginPath();let but=false;
a.forEach((v,i)=>{if(v===null){but=false;return}const x=i*W/(a.length-1),y=H-10-(v-lo)/r*(H-24);but?g.lineTo(x,y):g.moveTo(x,y);but=true});g.stroke();
if(bien){g.fillStyle='#8598bb';g.font='14px system-ui';g.fillText(hi.toFixed(0),4,14);g.fillText(lo.toFixed(0),4,H-4)}}
function o(v){const td=document.createElement('td');td.textContent=v??'--';return td}
function bang(){const b=q('ls');b.textContent='';ds.slice().reverse().forEach(r=>{const tr=document.createElement('tr');[r.gio.replace('_',' '),r.t,r.bpm,r.tt,r.ai,r.kieu].forEach(v=>tr.appendChild(o(v)));b.appendChild(tr)});
if(!ds.length)b.innerHTML='<tr><td colspan="6">Chưa có kết quả</td></tr>'}
function bip(){if(!ac)return;const s=ac.createOscillator(),v=ac.createGain();s.frequency.value=880;v.gain.value=.15;s.connect(v);v.connect(ac.destination);s.start();s.stop(ac.currentTime+.18)}
async function goi(u){const r=await fetch(u,{cache:'no-store',signal:AbortSignal.timeout?AbortSignal.timeout(4000):undefined});return r.json()}
function hien(d){
q('t').textContent=d.t===null?'--':d.t.toFixed(1);q('b').textContent=d.bpm??'--';
q('tt').textContent=d.tt;q('tt').className='the m'+d.muc;
q('ghit').textContent=d.t===null?'Cảm biến nhiệt mất kết nối':'Đo cách trán khoảng 2 cm';
q('goi').textContent=!d.cbtim?'Cảm biến tim mất kết nối':!d.tay?'Đặt ngón tay lên cảm biến, ấn nhẹ':d.bpm===null?'Đang đo, giữ yên tay khoảng 8 giây...':'Chất lượng tín hiệu: '+d.cl+'%';
q('cl').style.width=(d.tay?(d.bpm===null?d.tien:d.cl):0)+'%';
q('tim').className=d.bpm?'dap':'';if(d.bpm)q('tim').style.setProperty('--nhip',(60/d.bpm)+'s');
const k=d.kq;
if(k){q('ai').textContent=k.ten;q('ai').style.color=MAU[k.ai];q('khuyen').textContent=k.khuyen;
q('moc').textContent=(d.ai===null?'Kết quả gần nhất':'Đang đo')+' ('+k.gio.replace('_',' ')+'): '+k.t+' °C, '+k.bpm+' lần/phút';
const l=q('buoc');if(l.dataset.k!==k.buoc.join()){l.dataset.k=k.buoc.join();l.textContent='';k.buoc.forEach(x=>{const li=document.createElement('li');li.textContent=x;l.appendChild(li)})}}
document.querySelectorAll('.muc span').forEach((s,i)=>s.style.background=k&&i<=k.ai?MAU[k.ai]:'#1b2845');
ve('c',d.song,'#22d3ee');
if(Date.now()-lan>=1000){lan=Date.now();xt.push(d.t);xb.push(d.bpm);if(xt.length>120){xt.shift();xb.shift()}ve('ct',xt,'#fbbf24',1);ve('cb',xb,'#fb7185',5)}
if(d.muc===2&&Date.now()-keu>800){keu=Date.now();bip()}}
async function lay(){try{const d=await goi('/data?g='+gio());hien(d);q('mang').textContent='🟢 Trực tuyến';
if(d.ban!==ban){ds=await goi('/ls');ban=d.ban;bang()}}catch(e){q('mang').textContent='🔴 Mất kết nối'}
q('dh').textContent=new Date().toLocaleTimeString('vi-VN');setTimeout(lay,350)}
q('ten').value=localStorage.getItem('bn')||'';q('ten').oninput=e=>localStorage.setItem('bn',e.target.value);
q('am').onclick=()=>{if(ac){ac.close();ac=null;q('am').textContent='🔇 Bật âm báo'}else{ac=new AudioContext();q('am').textContent='🔊 Tắt âm báo'}};
q('luu').onclick=async()=>{try{const r=await goi('/luu?g='+gio());if(!r.ok)alert('Chưa có số đo để lưu')}catch(e){alert('Không lưu được')}};
q('xoa').onclick=async()=>{if(confirm('Xóa toàn bộ lịch sử?'))try{await goi('/xoa')}catch(e){}};
q('in').onclick=()=>print();
q('csv').onclick=()=>{const c=v=>'"'+String(v??'').replace(/"/g,'""')+'"';
const s='\\ufeff'+[['Mã bệnh nhân','Thời gian','Thân nhiệt','Nhịp tim','Đánh giá','AI','Cách lưu']].concat(ds.map(r=>[q('ten').value,r.gio.replace('_',' '),r.t,r.bpm,r.tt,r.ai,r.kieu])).map(r=>r.map(c).join(',')).join('\\n');
const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([s],{type:'text/csv'}));a.download='ket_qua_do.csv';a.click()};
lay();
</script></body></html>""".encode()


# ================= MAY CHU WEB =================
def mo_wifi():
    w = network.WLAN(network.STA_IF)
    w.active(True)
    try:
        if not w.isconnected():
            w.connect(WIFI_TEN, WIFI_PASS)
            for i in range(20):
                if w.isconnected():
                    break
                time.sleep(1)
    except OSError as e:
        print("Loi WiFi:", e)
    if not w.isconnected():
        print("Khong co WiFi, chi hien tren man hinh")
        return None, "Khong co WiFi"
    ip = w.ifconfig()[0]
    sv = socket.socket()
    sv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sv.bind(("0.0.0.0", 80))
    sv.listen(4)
    sv.setblocking(False)
    print("Mo trinh duyet: http://" + ip)
    return sv, ip


def phuc_vu(sv, d, ls, st):
    try:
        kh, _ = sv.accept()
    except OSError:
        return
    try:
        kh.settimeout(0.3)
        yc = kh.recv(1024)
        cuoi = yc
        while cuoi and b"\r\n\r\n" not in cuoi:
            them = kh.recv(512)
            if not them:
                break
            cuoi = cuoi[-4:] + them
        phan = yc.split(b" ")
        dg = phan[1].decode() if len(phan) > 2 else ""
        if not dg:
            return
        if "?g=" in dg:
            st["gio"] = dg.split("?g=")[1]
        loai = b"application/json"
        if dg.startswith("/data"):
            d["ban"] = ls.ban
            nd = json.dumps(d).encode()
        elif dg.startswith("/luu"):
            ok = d["t"] is not None or d["bpm"] is not None
            if ok:
                ls.them(st["gio"], d["t"], d["bpm"], d["tt"], d["muc_ai"], "Bấm nút")
            nd = json.dumps({"ok": ok}).encode()
        elif dg.startswith("/ls"):
            nd = json.dumps(ls.ds).encode()
        elif dg.startswith("/xoa"):
            ls.xoa()
            nd = b"{}"
        else:
            loai, nd = b"text/html; charset=utf-8", TRANG
        kh.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: " + loai +
                   b"\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n")
        kh.sendall(nd)
    except OSError:
        pass
    finally:
        kh.close()


# ================= CHUONG TRINH CHINH =================
def chay():
    coi = Coi(14)
    for i in range(2):                        # tit 2 tieng khi khoi dong
        coi.bat(True)
        time.sleep_ms(100)
        coi.bat(False)
        time.sleep_ms(100)
    oled = mo_man_hinh()
    nhiet = NhietKe(SoftI2C(scl=Pin(22), sda=Pin(21), freq=100000))
    tim = NhipTim(SoftI2C(scl=Pin(18), sda=Pin(19), freq=400000))
    for ten, bus, dc in (("Cam bien nhiet (SCL 22, SDA 21)", nhiet.i2c, 0x5A),
                         ("Cam bien tim   (SCL 18, SDA 19)", tim.i2c, 0x57)):
        print(ten, "-> OK" if dc in bus.scan() else "-> KHONG THAY, kiem tra day/chan")
    sv, ip = mo_wifi()
    tim.khoi_dong()
    ls = LichSu()
    st = {"gio": "--"}
    kq = None                                 # ket qua AI gan nhat
    moc_nhiet = moc_giay = time.ticks_ms() - 1000
    moc_on, da_luu = None, False
    try:
        while True:
            try:
                tim.doc()
                nay = time.ticks_ms()
                moi_giay = time.ticks_diff(nay, moc_giay) >= 1000
                if time.ticks_diff(nay, moc_nhiet) >= 200:
                    moc_nhiet = nay
                    nhiet.doc()
                if moi_giay:
                    moc_giay = nay
                    tim.tinh()
                    tim.doc()

                t, bpm = nhiet.t, tim.bpm
                tt, mh, muc = danh_gia(t, bpm)
                ai, buoc = hoi_ai(t, bpm)
                if ai is not None:
                    muc = max(muc, 2 if ai == 2 else 0)
                    kq = {"t": t, "bpm": bpm, "ai": ai, "ten": AI_WEB[ai],
                          "khuyen": AI_KHUYEN[ai], "buoc": buoc, "gio": st["gio"]}

                # tu luu 1 lan cho moi lan dat tay, sau 5 giay on dinh
                if not tim.co_tay:
                    moc_on, da_luu = None, False
                elif bpm is None:
                    moc_on = None
                elif moc_on is None:
                    moc_on = nay
                elif not da_luu and time.ticks_diff(nay, moc_on) >= 5000:
                    ls.them(st["gio"], t, bpm, tt, ai, "Tự động")
                    da_luu = True

                d = {"t": t, "bpm": bpm, "tt": tt, "mh": mh, "muc": muc,
                     "muc_ai": ai, "ai": ai, "kq": kq, "tay": tim.co_tay,
                     "cbtim": tim.ok, "cl": tim.chat_luong,
                     "tien": min(100, len(tim.song) // 3)}

                if moi_giay:
                    ve_man_hinh(oled, d, ip)
                    print("Nhiet:", t, "| Tim:", bpm, "| Tin hieu:", tim.chat_luong,
                          "| IR:", tim.ir, "|", mh)
                    gc.collect()

                if muc == 2:
                    coi.bat(nay % 400 < 200)
                elif t is not None and t >= SOT_NHE:
                    coi.bat(nay % 2000 < 200)
                else:
                    coi.bat(False)

                if sv:
                    d["song"] = [int(v) for v in tim.song[-150:]]
                    phuc_vu(sv, d, ls, st)
            except Exception as e:            # mot loi nho khong lam dung ca may
                print("Loi:", repr(e))
                time.sleep_ms(500)
            time.sleep_ms(10)
    finally:
        coi.bat(False)
        if sv:
            sv.close()


if __name__ == "__main__":
    chay()