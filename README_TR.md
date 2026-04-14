# LinkedIn İş Otomasyon Boru Hattı 🚀

Bu proje, LinkedIn iş ilanlarını otomatik olarak çekip yerel bir dil modeli (LLM - Ollama) ile doğrudan sizin CV'nize göre analiz eden ve Telegram üzerinden size eyleme dökülebilir bildirimler atan uçtan uca bir otomasyon sistemidir.

## Özellikler
- **Anti-Bot Korumalı Scraper**: LinkedIn'in güvenlik önlemlerine takılmamak için WSL/Host üzerinde kalıcı bir Chrome profili kullanır.
- **Agentik CV Okuma**: Herhangi bir PDF formatındaki özgeçmişinizi okur ve LLM ajanı vasıtasıyla kodların anlayabileceği JSON şemasına otomatik dönüştürür.
- **Akıllı Filtreleme**: İlanları size uygunluğuna göre 0-100 arası puanlar, eşleşme veya eksik donanım sebeplerini net olarak belirtir.
- **Cold Email Jeneratörü**: Eşleşen ilanlar için anında taslak soğuk e-postalar yazar.
- **Telegram Bot Kontrolü**: Tüm süreç cebinizdedir. Taslağı beğendiğinizde `/approve_<jobId>` komutu göndererek son, gönderime hazır "Cold Email"inizin oluşturulmasını sağlarsınız.

## Gereksinimler
1. **WSL (Windows Subsystem for Linux) / Ubuntu** ortamı.
2. **Python 3.10+**
3. **Docker & Docker Compose** (n8n sunucusu için).
4. **Ollama** yüklü olmalı ve `qwen2.5:14b` modeli indirilmiş olmalı (`ollama run qwen2.5:14b`).

## Hızlı Kurulum

1. **Repoyu klonlayın, sanal ortam oluşturun ve gereksinimleri yükleyin:**
   ```bash
   git clone https://github.com/isobed18/linkedin_job_scraper.git
   cd linkedin_job_scraper
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Çevre Değişkenleri Set Edin (.env):**
   Ana klasör içinde `.env` adında bir dosya oluşturup doldurun:
   ```env
   SENDER_EMAIL=sizin_mailiniz@gmail.com    # (OPSİYONEL - 2. Fazda kullanılacaktır)
   EMAIL_PASSWORD=google_uygulama_sifreniz  # (OPSİYONEL)
   RECEIVER_EMAIL=alici_mail@gmail.com      # (OPSİYONEL)
   TELEGRAM_BOT_TOKEN=botfatherdan_alinan_token
   TELEGRAM_CHAT_ID=telegram_chat_idniz
   OLLAMA_MODEL=qwen2.5:14b                 # Kullanılacak modelin adı
   ```
   *Not: Chat ID'nizi bilmiyorsanız telegram botunuza mesaj atıp `python3 get_chat_id.py` çalıştırın. Ayrıca e-posta alanları şimdilik kullanımı zorunlu değildir; ilan içlerinde e-posta bulmak çok nadir olduğundan, e-posta fonksiyonu önümüzdeki planlanan "Easy Apply/Mesajlaşma" otomasyon sürümünde aktif edilecektir.*

3. **CV'nizi Güncelleyin:**
   Son yeteneklerinizi içeren PDF CV'nizi klasöre atın ve ajanı tetikleyin:
   ```bash
   python3 update_cv_agent.py benim_cv.pdf
   ```
   > **⚠️ DİKKAT:** PDF okuyucu format kargaşasından dolayı bazı satırları yanlış algılayabilir. Ajan kodu çalıştırdıktan sonra her kelimenin tam kaydedildiğine emin olmak için **mutlaka `cv_profile.json` dosyanızı içine girerek düzenleyin/kontrol edin**!

4. **Sistemi Başlatın:**
   ```bash
   chmod +x start.sh
   ./start.sh
   ```
   *Eğer bu, sistemi ilk çalıştırışınızsa hesap girişini (cookies) kaydetmek için lütfen WSL üzerinden bir tur `python3 linkedin.py` komutunu manuel yazıp giriş yapın.*

5. **n8n Akışını İçe Aktarın:**
   `http://localhost:5678` adresine gidin ve projedeki `n8n_workflow_en.json` (veya testler için `n8n_test_workflow.json`) dosyasını "Import" edin.

---
*İshak Yorgancı tarafından geliştirilmiştir.*
