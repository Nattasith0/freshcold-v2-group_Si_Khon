# As-Is Architecture Blueprint: ColdStore-v1

- **ผู้จัดทำ:** ณัฐสิทธิ์ มะโนชัย
- **โครงการ:** FreshCold-v2
- **รหัสกิจกรรม:** LAB-ENGSE209-W04

## 1. Static Analysis Summary

วิเคราะห์ `coldstore_legacy.py` ด้วยโมดูล `ast` ของ Python โดยไม่รันโปรแกรมเดิม

| ฟังก์ชัน | บรรทัด | LOC | ตัวแปร Global ที่ใช้จริง | จุดตัดสินใจ |
|---|---|---:|---|---:|
| `init_system_data()` | 24–84 | 61 | `global_inventory` | 0 |
| `load_data_from_disk()` | 87–104 | 18 | `DATA_FILE_PATH`, `global_inventory` | 2 |
| `save_data_to_disk()` | 106–114 | 9 | `DATA_FILE_PATH`, `global_inventory` | 1 |
| `process_inbound()` | 117–178 | 62 | `global_inventory` | 6 |
| `process_outbound_order()` | 180–214 | 35 | `global_inventory` | 4 |
| `simulate_sensor_telemetry()` | 217–271 | 55 | `global_inventory`, `global_sensors` | 7 |
| `view_inventory_status()` | 274–291 | 18 | `global_inventory` | 2 |
| `main_menu()` | 294–328 | 35 | `DATA_FILE_PATH`, `global_current_user` | 7 |

จุดตัดสินใจนับจาก `if`, `elif`, `for`, `while` และ `except`

**ข้อสังเกต**

- `global_inventory` ถูกใช้ใน 7 จาก 8 ฟังก์ชัน แสดงว่าฟังก์ชันส่วนใหญ่ผูกกับข้อมูลส่วนกลางชุดเดียวกัน
- `process_inbound()` ยาวที่สุด 62 บรรทัด เพราะรวมการรับข้อมูล กฎอุณหภูมิ และการบันทึกไว้ด้วยกัน
- `init_system_data()` ยาว 61 บรรทัดแต่ไม่มีจุดตัดสินใจ เพราะเป็นข้อมูลตั้งต้น ความยาวจึงไม่ได้บอกความซับซ้อนเสมอไป
- `main_menu()` และ `simulate_sensor_telemetry()` มีจุดตัดสินใจมากที่สุด ฟังก์ชันละ 7 จุด
- ไม่พบฟังก์ชันที่ใช้ `global_system_logs` และ `global_is_locked`

ผลลัพธ์ฉบับเต็ม: [static_analysis_summary.txt](static_analysis_summary.txt)

สคริปต์ที่ใช้: [analyze_legacy.py](analyze_legacy.py)

## 2. As-Is Call Graph

```mermaid
flowchart TD
    main_menu --> load_data_from_disk
    main_menu -->|"เมนู 1"| view_inventory_status
    main_menu -->|"เมนู 2"| process_inbound
    main_menu -->|"เมนู 3"| process_outbound_order
    main_menu -->|"เมนู 4"| simulate_sensor_telemetry
    main_menu -->|"เมนู 5 และ 6"| save_data_to_disk
    load_data_from_disk -->|"ไม่มีไฟล์ หรืออ่านไม่สำเร็จ"| init_system_data
    load_data_from_disk -->|"ไม่มีไฟล์"| save_data_to_disk
    process_inbound --> save_data_to_disk
    process_outbound_order --> save_data_to_disk
    simulate_sensor_telemetry --> save_data_to_disk
    save_data_to_disk --> DB[("coldstore_data.json")]
    DB --> load_data_from_disk
```

**ภาพที่ 1** การเรียกฟังก์ชันภายใน `coldstore_legacy.py` เริ่มจาก `main_menu()`

- ลูกศรระหว่างฟังก์ชันหมายถึงการเรียกใช้ ส่วนลูกศรที่ต่อกับ `coldstore_data.json` หมายถึงการเขียนและอ่านไฟล์
- `save_data_to_disk()` ถูกเรียกจาก 5 ฟังก์ชัน รวม 7 ตำแหน่ง ได้แก่ บรรทัด 104, 134, 172, 208, 270, 321 และ 325
- `view_inventory_status()` อ่านข้อมูลเพื่อแสดงผลเท่านั้น จึงไม่เรียกบันทึกไฟล์

## 3. As-Is Module Diagram

```mermaid
classDiagram
    class coldstore_legacy {
        <<module>>
        +dict global_inventory
        +list global_sensors
        +list global_system_logs
        +str global_current_user
        +bool global_is_locked
        +str DATA_FILE_PATH
        +init_system_data()
        +load_data_from_disk()
        +save_data_to_disk()
        +process_inbound()
        +process_outbound_order()
        +simulate_sensor_telemetry()
        +view_inventory_status()
        +main_menu()
    }
```

**ภาพที่ 2** ตัวแปร Global 6 ตัว และฟังก์ชัน 8 ตัวในโมดูลเดียว

- โค้ดเดิมไม่มี Class กล่องนี้จึงแทนโมดูล และใช้ `<<module>>` กำกับไว้
- เครื่องหมาย `+` หมายถึงส่วนอื่นเข้าถึงได้โดยตรง เพราะ Python ไม่ได้ปิดกั้นตัวแปรและฟังก์ชันเหล่านี้
- การรับข้อมูล กฎธุรกิจ และการบันทึกไฟล์อยู่ในโมดูลเดียวกัน ไม่มีการแบ่งชั้น

## 4. As-Is Data Model

```mermaid
erDiagram
    InventoryItem {
        string sku PK "Key ของ global_inventory"
        string name
        string category
        int quantity
        string unit
        float price_per_unit
        string zone_id
        float temp_min
        float temp_max
        string mfg_date "YYYY-MM-DD"
        string base_expiry_date "YYYY-MM-DD"
        string current_expiry_date "YYYY-MM-DD"
        int degradation_penalty_hours
    }
    SensorReading {
        string reading_id "ไม่รับประกันว่าไม่ซ้ำ"
        string zone_id
        float temperature
        float humidity
        string timestamp "YYYY-MM-DD HH:MM:SS"
    }
    InventoryItem }o..o{ SensorReading : "จับคู่ด้วย zone_id ในโค้ด"
```

**ภาพที่ 3** โครงสร้าง Dictionary ของสินค้าและค่าที่อ่านจากเซนเซอร์

- `InventoryItem` และ `SensorReading` เป็นชื่อที่ตั้งเพื่ออธิบาย Dictionary โค้ดเดิมไม่มี Class สองชื่อนี้
- `sku` เป็น Key ของ `global_inventory` ไม่ได้เป็นฟิลด์ใน Dictionary ของสินค้า
- วันที่และเวลาเก็บเป็นข้อความ และวันที่รับเข้าไม่ผ่านการตรวจรูปแบบ (บรรทัด 153–154)
- ความสัมพันธ์เป็นเส้นประ เพราะโค้ดเทียบ `zone_id` ที่บรรทัด 257 โดยไม่มี Foreign Key
- `save_data_to_disk()` บันทึกเฉพาะ `global_inventory` ข้อมูล `SensorReading` จึงหายเมื่อปิดโปรแกรม

## 5. As-Is Sequence Diagram: process_outbound_order()

```mermaid
sequenceDiagram
    actor A as ผู้ใช้ A
    actor B as ผู้ใช้ B
    participant P as process_outbound_order
    participant G as global_inventory
    participant F as save_data_to_disk
    Note over G: สมมติ quantity = 10
    A->>P: ขอจ่าย 8
    P->>G: ตรวจ quantity >= 8 (บรรทัด 203)
    G-->>P: 10 ผ่าน
    B->>P: ขอจ่าย 8
    P->>G: ตรวจ quantity >= 8 (บรรทัด 203)
    G-->>P: 10 ผ่าน เพราะ A ยังไม่ได้หัก
    Note over P,G: จุดเสี่ยง Race Condition<br/>time.sleep(0.5) บรรทัด 205
    P->>G: A หัก 8 เหลือ 2 (บรรทัด 206)
    P->>F: บันทึก (บรรทัด 208)
    P->>G: B หัก 8 เหลือ -6 (บรรทัด 206)
    P->>F: บันทึก (บรรทัด 208)
    P-->>A: SUCCESS
    P-->>B: SUCCESS ทั้งที่ของไม่พอ
```

**ภาพที่ 4** จุดเสี่ยง Race Condition เมื่อมีคำสั่งจ่ายสองรายการพร้อมกัน (จำนวนเป็นค่าสมมติ)

- โปรแกรมตรวจสต็อกที่บรรทัด 203 แต่หักจริงที่บรรทัด 206 โดยมี `time.sleep(0.5)` คั่นที่บรรทัด 205 และไม่มี Lock
- คำสั่งที่เข้ามาระหว่างนั้นจะเห็นสต็อกเดิม จึงผ่านเงื่อนไขทั้งคู่และจ่ายเกินจำนวนจริงได้

**ข้อจำกัด:** ภาพนี้วิเคราะห์จากโค้ด ไม่ได้มาจากการทดลอง

- เปิดโปรแกรมหน้าต่างเดียว: ทำงานทีละคำสั่ง จึงไม่เกิดปัญหานี้
- หลาย Thread ใช้หน่วยความจำร่วมกัน: สต็อกติดลบได้ตามภาพ
- เปิดสองหน้าต่าง: แต่ละหน้าต่างมีข้อมูลของตัวเอง ผู้ที่บันทึกทีหลังจะเขียนทับ ไฟล์จึงเหลือ 2 ทั้งที่จ่ายรวม 16

## 6. Identified Architectural Hotspots

จัดอันดับจากผลต่อข้อมูลสินค้าและจำนวนส่วนที่ได้รับผลกระทบ ความเสี่ยงเหล่านี้วิเคราะห์จากโค้ด ไม่ได้ทดลองให้เกิดจริง

| อันดับ | Hotspot | ระดับ |
|---:|---|---|
| 1 | ตรวจและหักสต็อกโดยไม่มี Lock | High |
| 2 | บันทึกไฟล์ทับของเดิมโดยตรง | High |
| 3 | หลายฟังก์ชันใช้ข้อมูลส่วนกลางร่วมกัน | High |
| 4 | เซนเซอร์แก้ข้อมูลสินค้าโดยตรง | Medium |

### HOTSPOT-01: ตรวจและหักสต็อกโดยไม่มี Lock (High)

- **ตำแหน่ง:** `process_outbound_order()` บรรทัด 203–208
- **สาเหตุ:** ตรวจจำนวนที่บรรทัด 203 แต่หักที่บรรทัด 206 โดยมี `time.sleep(0.5)` คั่น และไม่มี Lock
- **ผลกระทบ:** ถ้ามีคำสั่งจ่ายพร้อมกัน ทั้งคู่อาจผ่านเงื่อนไขและจ่ายเกินสต็อกจริง
- **เหตุผลของระดับ:** จำนวนสินค้าเป็นข้อมูลหลักของระบบ ถ้าผิดจะกระทบการจ่ายสินค้าโดยตรง

### HOTSPOT-02: บันทึกไฟล์ทับของเดิมโดยตรง (High)

- **ตำแหน่ง:** `save_data_to_disk()` บรรทัด 109–114
- **สาเหตุ:** เปิดไฟล์ด้วยโหมด `"w"` ซึ่งล้างข้อมูลเดิมก่อนเขียนใหม่ และไม่มีไฟล์สำรอง
- **ผลกระทบ:** ถ้าโปรแกรมหยุดระหว่างเขียน ไฟล์อาจว่างหรือไม่สมบูรณ์ เมื่อเปิดครั้งต่อไป ระบบจะใช้ข้อมูลตั้งต้นแทน (บรรทัด 97–101)
- **เหตุผลของระดับ:** ข้อมูลทั้งคลังอยู่ในไฟล์เดียว จึงเสี่ยงสูญหายพร้อมกันทั้งหมด

### HOTSPOT-03: หลายฟังก์ชันใช้ข้อมูลส่วนกลางร่วมกัน (High)

- **ตำแหน่ง:** `global_inventory` เช่น บรรทัด 133, 157, 206 และ 263
- **สาเหตุ:** ตัวแปรนี้ถูกใช้ใน 7 จาก 8 ฟังก์ชัน และส่วนรับสินค้า จ่ายสินค้า และเซนเซอร์แก้ข้อมูลได้โดยตรง
- **ผลกระทบ:** เมื่อข้อมูลผิด จะหาต้นเหตุได้ยาก และการแก้โครงสร้างข้อมูลอาจกระทบหลายฟังก์ชัน
- **เหตุผลของระดับ:** เป็นจุดเชื่อมของเกือบทั้งระบบ จึงแยกทดสอบหรือแก้ทีละส่วนได้ยาก

### HOTSPOT-04: เซนเซอร์แก้ข้อมูลสินค้าโดยตรง (Medium)

- **ตำแหน่ง:** `simulate_sensor_telemetry()` บรรทัด 256–263
- **สาเหตุ:** เพิ่ม Penalty 24 ชั่วโมงทุกครั้งที่ค่าที่อ่านสูงกว่าเกณฑ์ โดยไม่ดูว่าอุณหภูมิสูงนานเท่าใด
- **ผลกระทบ:** ชั่วโมงสะสมอาจสูงเกินจริง และ `current_expiry_date` ไม่ถูกปรับตาม
- **เหตุผลของระดับ:** กระทบการประเมินอายุสินค้า แต่ไม่ได้ทำให้จำนวนสต็อกผิดหรือไฟล์สูญหาย
