# TEKNOFEST İHA Telemetri — Teknik & Mülakat Rehberi

## 1. MAVLink `seq` ile Paket Kaybı Hesabı
- Her `(sysid, compid)` çifti gönderdiği her pakette 8-bit `seq` alanını 1 artırır.
- `gap = (seq - last - 1) & 0xFF` formülüyle kayıp sayılır; `gap >= 128` atlamaları cihaz yeniden başlatması (`resets`) kabul edilip kayıp yazılmaz.

## 2. Saat Senkronu Olmadan Gecikme (RTT) ve SiK Dönüşümü
- `TIMESYNC(tc1=0, ts1=t_gönderim)` gönderilir; araç kendi zamanıyla cevapladığında `RTT = şimdi - ts1`.
- SiK `RADIO_STATUS` ham değerleri: `dBm ≈ raw / 1.9 - 127`, `SNR ≈ (rssi - noise) / 1.9`.

## 3. 433 MHz vs 915 MHz Seçimi
- 433 MHz aynı mesafede ~6,5 dB daha az serbest uzay yol kaybına (FSPL) sahiptir; ancak Fresnel bölgesi daha geniştir ve anten boyu daha uzundur.
- `telemetri/channel_sim.py` ve `telemetri/html_report.py` **sentetik** Gilbert-Elliott burst-loss modeliyle üç bandı (433/868/915 MHz) karşılaştırmalı inline-SVG raporda gösterir.
- `telemetri/mission_check.py` yüklemeden önce CSV görev dosyalarını irtifa, geofence ve tekrar eden waypoint açısından denetler.

## 4. Dürüst Çerçeve
- Bu depoda paylaşılan veriler **simülasyon ve kısa menzil doğrulama testleri** içindir; `%2` değeri bir **hedef eşiktir**, sahada ölçülmüş kayıt iddiası değildir.
