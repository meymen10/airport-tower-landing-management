# Süreç Tanımları


import random
import time
from dataclasses import dataclass, field
from typing import Optional

# Veri Modeli

# Bir uçağı ve iniş kuyruğundaki öncelik bilgilerini temsili
@dataclass
class Aircraft:
    flight_code: str
    category: str          # SCHEDULED | MEDICAL | CRITICAL
    airborne_minutes: int  # Havada kalma süresi (dakika)
    priority_score: float = field(init=False)
    entry_time: float = field(default_factory=time.time)  # FIFO tiebreak

    def __post_init__(self):
        self.priority_score = self._calculate_priority()

    def _calculate_priority(self) -> float:
        """
        Öncelik skorunu kurallara göre hesaplarnıyor
        CRITICAL  -> 100
        MEDICAL   -> 80
        SCHEDULED -> airborne_minutes * 0.5
        """
        if self.category == "CRITICAL":
            return 100.0
        elif self.category == "MEDICAL":
            return 80.0
        else:  # SCHEDULED
            return self.airborne_minutes * 0.5

    def landing_message(self) -> str:
        # Log mesajlarının gönderilmesi
        if self.category == "CRITICAL":
            reason = "ACİL DURUM nedeniyle öncelikli iniş yaptı"
        elif self.category == "MEDICAL":
            reason = "TIBBİ ACİL DURUM nedeniyle öncelikli iniş yaptı"
        else:
            reason = "güvenli bir şekilde iniş yaptı"
        return (
            f"[PİST] {self.flight_code} kodlu uçak {reason}. "
            f"(Kategori: {self.category}, Skor: {self.priority_score})"
        )

    def queue_message(self) -> str:
        return (
            f"[SİSTEM] {self.flight_code} iniş sırasına alındı. "
            f"(Öncelik Skoru: {self.priority_score})"
        )


# Max-Heap 

class MaxHeap:
    """
    - insert      : O(log n)
    - extract_max : O(log n)
    Aynı skor olursa daha küçük entry_time (daha önce giren) önce gelir.
    """

    def __init__(self):
        self._data: list[Aircraft] = []  # 0-indexed dizi

    # ---- Yardımcı indeks hesaplama fonksiyonları ----

    def _parent(self, i: int) -> int:
        return (i - 1) // 2

    def _left_child(self, i: int) -> int:
        return 2 * i + 1

    def _right_child(self, i: int) -> int:
        return 2 * i + 2

    def _has_parent(self, i: int) -> bool:
        return i > 0

    def _has_left(self, i: int) -> bool:
        return self._left_child(i) < len(self._data)

    # ---- Öncelik karşılaştırması ----

    def _higher_priority(self, a: Aircraft, b: Aircraft) -> bool:
        """a, b'den daha yüksek önceliğe sahipse True döner."""
        if a.priority_score != b.priority_score:
            return a.priority_score > b.priority_score
        # Aynı skor daha erken giren (küçük entry_time) önce
        return a.entry_time < b.entry_time

    # Heap işlemleri

    def _swap(self, i: int, j: int) -> None:
        self._data[i], self._data[j] = self._data[j], self._data[i]

    def _sift_up(self, i: int) -> None:
        # Yukarı doğru ekleme yapılır
        while self._has_parent(i):
            p = self._parent(i)
            if self._higher_priority(self._data[i], self._data[p]):
                self._swap(i, p)
                i = p
            else:
                break

    def _sift_down(self, i: int) -> None:
        # Çıkarma sonrası heap özelliğinin düzenlemesi
        n = len(self._data)
        while self._has_left(i):
            highest = i
            left  = self._left_child(i)
            right = self._right_child(i)
            if left  < n and self._higher_priority(self._data[left],  self._data[highest]):
                highest = left
            if right < n and self._higher_priority(self._data[right], self._data[highest]):
                highest = right
            if highest != i:
                self._swap(i, highest)
                i = highest
            else:
                break

    # Piste uçak ekleme ve çıkarma

    def insert(self, aircraft: Aircraft) -> None:
        # Uçak ekleme fonksiyonu
        self._data.append(aircraft)
        self._sift_up(len(self._data) - 1)

    def extract_max(self) -> Optional[Aircraft]:
        # En yüksek öncelikli uçağın çıkartılması
        if self.is_empty():
            return None
        self._swap(0, len(self._data) - 1)
        top = self._data.pop()
        if not self.is_empty():
            self._sift_down(0)
        return top

    def is_empty(self) -> bool:
        return len(self._data) == 0

    def size(self) -> int:
        return len(self._data)

    def snapshot(self) -> list[Aircraft]:
        # Heap içeriğini döndürür
        return list(self._data)



# Uçak Üretimi ve Dosya İşlemleri


def load_flight_codes(filepath: str) -> list[str]:
    """Uçuş kodlarını dosyadan yükler."""
    codes = []
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    codes.append(line.split(",")[0].strip())
    except FileNotFoundError:
        codes = ["TK101", "LH456", "UA911", "PC102", "BA292", "EK501"]
    return codes


def generate_random_aircraft(used_codes: set, flight_codes_path: str) -> Aircraft:
    """
    Rastgele bir uçak oluşturur.
    Kategori ağırlıklı rastgele seçilir; uçuş kodu dosyadan alınır.
    """
    all_codes = load_flight_codes(flight_codes_path)
    available = [c for c in all_codes if c not in used_codes] or all_codes
    code = random.choice(available)

    category = random.choices(
        ["SCHEDULED", "MEDICAL", "CRITICAL"],
        weights=[70, 20, 10],
        k=1
    )[0]

    airborne = {
        "CRITICAL": random.randint(5, 40),
        "MEDICAL":  random.randint(10, 60),
        "SCHEDULED": random.randint(20, 180),
    }[category]

    return Aircraft(flight_code=code, category=category, airborne_minutes=airborne)


def load_planned_scenario(filepath: str) -> list[Aircraft]:
    """
    Planlı senaryo dosyasından uçak listesi yükler.
    Format satırı: UCUS_KODU,KATEGORI,HAVADA_KALMA_DK
    """
    aircraft_list = []
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = line.split(",")
                if len(parts) < 3:
                    continue
                code     = parts[0].strip()
                category = parts[1].strip().upper()
                try:
                    airborne = int(parts[2].strip())
                except ValueError:
                    continue
                if category not in ("SCHEDULED", "MEDICAL", "CRITICAL"):
                    continue
                aircraft_list.append(Aircraft(
                    flight_code=code, category=category, airborne_minutes=airborne
                ))
    except FileNotFoundError:
        pass
    return aircraft_list



# Log Modeli


@dataclass
class LogEntry:
    # Süreç kaydı oluşturulması
    message: str
    entry_type: str  # "system" | "landing" | "tower" | "error" | "emergency"



# Pist Simülasyonu
class AirportSimulator:
    """
    Tek pist iniş yönetim simülatörü.
    Kuyruk: MaxHeap (sıfırdan gerçeklenmiş).
    """

    def __init__(self, flight_codes_path: str = "data/flight_codes.txt"):
        self.flight_codes_path = flight_codes_path
        self.heap       = MaxHeap()
        self.used_codes : set   = set()
        self.landed_count: int  = 0
        self.total_added : int  = 0
        self.log         : list[LogEntry] = []

    # ---- Uçak ekleme ----

    def _enqueue(self, aircraft: Aircraft) -> LogEntry:
        """İç yardımcı: uçağı heap'e ekler ve log kaydı üretir."""
        self.heap.insert(aircraft)
        self.used_codes.add(aircraft.flight_code)
        self.total_added += 1
        entry = LogEntry(
            message=aircraft.queue_message(),
            entry_type="system"
        )
        self.log.append(entry)
        return entry

    def add_random_aircraft(self) -> list[LogEntry]:
        """Rastgele uçak üretir ve kuyruğa ekler."""
        ac = generate_random_aircraft(self.used_codes, self.flight_codes_path)
        return [self._enqueue(ac)]

    def add_aircraft_manual(self, code: str, category: str, airborne: int) -> list[LogEntry]:
        """Manuel uçak ekler."""
        # Aynı koda sahip uçak varsa hata döndür
        if code in self.used_codes:
            e = LogEntry(
                f"[HATA] '{code}' kodlu uçak zaten kuyrukta var! Farklı bir kod kullanın.",
                "error"
            )
            self.log.append(e)
            return [e]
        
        ac = Aircraft(flight_code=code, category=category, airborne_minutes=airborne)
        return [self._enqueue(ac)]

    def load_planned_and_enqueue(self, filepath: str) -> list[LogEntry]:
        """Planlı senaryo dosyasından tüm uçakları kuyruğa ekler."""
        aircraft_list = load_planned_scenario(filepath)
        if not aircraft_list:
            e = LogEntry("[HATA] Dosya okunamadı veya geçerli satır yok!", "error")
            self.log.append(e)
            return [e]
        
        results = []
        for ac in aircraft_list:
            # Aynı koda sahip uçak varsa skip et
            if ac.flight_code in self.used_codes:
                skip_msg = LogEntry(
                    f"[UYARI] '{ac.flight_code}' zaten kuyrukta var, atlandı.",
                    "error"
                )
                results.append(skip_msg)
                self.log.append(skip_msg)
                continue
            
            results.append(self._enqueue(ac))
        
        return results if results else [
            LogEntry("[HATA] Geçerli ve yeni uçak yok!", "error")
        ]

    # ---- İniş işlemleri ----

    def _build_landing_entries(self, aircraft: Aircraft, emergency: bool = False) -> list[LogEntry]:
        """İniş için kule + pist log kayıtlarını üretir."""
        self.landed_count += 1
        tower = LogEntry(
            message=">>> KULE: Sonraki uçak için iniş izni verildi.",
            entry_type="tower"
        )
        landing = LogEntry(
            message=aircraft.landing_message(),
            entry_type="emergency" if emergency else "landing"
        )
        self.log.extend([tower, landing])
        return [tower, landing]

    def land_next(self) -> list[LogEntry]:
        """
        Normal iniş: heap'in tepesindeki (en yüksek öncelikli) uçağı indirir.
        Bu zaten CRITICAL > MEDICAL > SCHEDULED sıralamasını otomatik izler.
        """
        if self.heap.is_empty():
            e = LogEntry("[HATA] Kuyruk boş, indirilecek uçak yok!", "error")
            self.log.append(e)
            return [e]
        aircraft = self.heap.extract_max()
        return self._build_landing_entries(aircraft, emergency=False)

    def emergency_land(self) -> list[LogEntry]:
        """
        Acil iniş protokolü - FIFO'yla beraber kategori önceliği:
        1. CRITICAL varsa: En erken giren CRITICAL'ı indir (FIFO)
        2. CRITICAL yoksa: En erken giren MEDICAL'ı indir (FIFO)
        3. Yoksa: En yüksek puanlı SCHEDULED'ı indir (FIFO)
        """
        if self.heap.is_empty():
            e = LogEntry("[ACİL HATA] Kuyruk boş, acil iniş yapacak uçak yok!", "error")
            self.log.append(e)
            return [e]

        snapshot = self.heap.snapshot()
        aircraft = None

        # CRITICAL varsa en erken gireni seç (FIFO)
        critical_list = [ac for ac in snapshot if ac.category == "CRITICAL"]
        if critical_list:
            aircraft = min(critical_list, key=lambda ac: ac.entry_time)
        else:
            # CRITICAL yoksa MEDICAL varsa en erken gireni seç (FIFO)
            medical_list = [ac for ac in snapshot if ac.category == "MEDICAL"]
            if medical_list:
                aircraft = min(medical_list, key=lambda ac: ac.entry_time)
            else:
                # Yoksa en yüksek puanlı SCHEDULED'ı seç (FIFO ile tiebreak)
                scheduled_list = [ac for ac in snapshot if ac.category == "SCHEDULED"]
                if scheduled_list:
                    scheduled_list.sort(key=lambda ac: (-ac.priority_score, ac.entry_time))
                    aircraft = scheduled_list[0]

        if not aircraft:
            aircraft = snapshot[0]

        # Heap'i yeniden inşa et (seçilen uçak hariç)
        new_heap = MaxHeap()
        for ac in snapshot:
            if ac != aircraft:
                new_heap.insert(ac)
        self.heap = new_heap

        return self._build_landing_entries(aircraft, emergency=True)

    # ---- Sorgular ----

    def get_queue_snapshot(self) -> list[Aircraft]:
        """Heap içeriğinin ham kopyasını döndürür."""
        return self.heap.snapshot()

    def get_stats(self) -> dict:
        return {
            "queued": self.heap.size(),
            "landed": self.landed_count,
            "total":  self.total_added,
        }

    def reset(self):
        self.heap        = MaxHeap()
        self.used_codes  = set()
        self.landed_count = 0
        self.total_added  = 0
        self.log.clear()
