# 🛒 Price Monitor Bot

쿠팡, 네이버쇼핑, 아마존의 상품 가격을 추적하고 가격 하락 시 텔레그램으로 알림을 받을 수 있는 봇입니다.

![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)
![License](https://img.shields.io/badge/License-MIT-green)

## ✨ 주요 기능

- 🔗 **상품 URL 등록** - 쿠팡, 네이버, 아마존 URL 지원
- ⏰ **자동 가격 체크** - 1시간마다 가격 모니터링
- 📉 **가격 하락 알림** - 5% 이상 하락 시 즉시 알림
- 🎯 **목표가 알림** - 원하는 가격 도달 시 알림
- 📊 **가격 변동 차트** - 30일간 가격 추이 시각화
- 🏆 **최저가 추적** - 역대 최저가 갱신 시 알림

## 📦 지원 쇼핑몰

| 쇼핑몰 | 상태 |
|--------|------|
| 🚀 쿠팡 | ✅ 지원 |
| 🟢 네이버 쇼핑/스마트스토어 | ✅ 지원 |
| 📦 아마존 (US, JP 등) | ✅ 지원 |

## 🚀 빠른 시작

### 1. 요구사항

- Python 3.11 이상
- Telegram 봇 토큰 ([@BotFather](https://t.me/BotFather)에서 발급)

### 2. 설치

```bash
# 저장소 클론
git clone https://github.com/yourusername/PriceMonitor.git
cd PriceMonitor

# 가상환경 생성 (권장)
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 의존성 설치
pip install -r requirements.txt

# Playwright 브라우저 설치 (선택사항)
playwright install chromium
```

### 3. 설정

```bash
# .env 파일 생성
cp .env.example .env

# .env 파일 편집
TELEGRAM_BOT_TOKEN=your_bot_token_here
```

### 4. 실행

```bash
python main.py
```

## 📱 사용법

### 텔레그램 명령어

| 명령어 | 설명 | 예시 |
|--------|------|------|
| `/start` | 봇 시작 | `/start` |
| `/add <URL>` | 상품 추가 | `/add https://www.coupang.com/vp/products/...` |
| `/list` | 내 상품 목록 | `/list` |
| `/check <ID>` | 가격 즉시 확인 | `/check 1` |
| `/target <ID> <가격>` | 목표가 설정 | `/target 1 50000` |
| `/chart <ID>` | 가격 차트 | `/chart 1` |
| `/delete <ID>` | 상품 삭제 | `/delete 1` |
| `/help` | 도움말 | `/help` |

### 상품 등록 예시

```
/add https://www.coupang.com/vp/products/7335597976
```

또는 URL만 보내도 자동 인식:
```
https://www.coupang.com/vp/products/7335597976
```

### 목표가 설정

```
/target 1 45000
```
→ 상품 ID 1번의 가격이 45,000원 이하로 떨어지면 알림

## 📁 프로젝트 구조

```
PriceMonitor/
├── main.py                 # 메인 실행 파일
├── requirements.txt        # 의존성
├── .env.example           # 환경변수 예시
├── PRD.md                 # 제품 요구사항 문서
├── README.md              # 이 파일
│
├── src/
│   ├── __init__.py
│   ├── config.py          # 설정 관리
│   │
│   ├── database/          # 데이터베이스
│   │   ├── __init__.py
│   │   ├── models.py      # SQLAlchemy 모델
│   │   └── db.py          # DB 매니저
│   │
│   ├── scrapers/          # 스크래퍼
│   │   ├── __init__.py
│   │   ├── base.py        # 베이스 클래스
│   │   ├── coupang.py     # 쿠팡
│   │   ├── naver.py       # 네이버
│   │   ├── amazon.py      # 아마존
│   │   └── factory.py     # 스크래퍼 팩토리
│   │
│   ├── bot/               # 텔레그램 봇
│   │   ├── __init__.py
│   │   ├── handlers.py    # 명령어 핸들러
│   │   └── telegram_bot.py # 봇 클래스
│   │
│   └── utils/             # 유틸리티
│       ├── __init__.py
│       ├── formatter.py   # 메시지 포매터
│       └── chart.py       # 차트 생성
│
└── tests/                 # 테스트
```

## ⚙️ 환경 변수

| 변수 | 설명 | 기본값 |
|------|------|--------|
| `TELEGRAM_BOT_TOKEN` | 텔레그램 봇 토큰 | (필수) |
| `DATABASE_URL` | SQLite DB 경로 | `sqlite+aiosqlite:///./price_monitor.db` |
| `CHECK_INTERVAL` | 가격 체크 주기 (초) | `3600` (1시간) |
| `LOG_LEVEL` | 로그 레벨 | `INFO` |

## 🔧 개발

### 테스트 실행

```bash
pytest tests/
```

### 코드 스타일

```bash
# 린팅
ruff check src/

# 포매팅
black src/
```

## 📝 알려진 제한사항

1. **아마존 CAPTCHA**: 짧은 시간에 많은 요청 시 CAPTCHA가 발생할 수 있습니다.
2. **HTML 구조 변경**: 쇼핑몰 페이지 구조 변경 시 스크래퍼 업데이트가 필요합니다.
3. **동적 페이지**: 일부 페이지는 JavaScript 렌더링이 필요할 수 있습니다.

## 🤝 기여

이슈 및 PR 환영합니다!

1. Fork
2. Feature branch 생성 (`git checkout -b feature/amazing-feature`)
3. Commit (`git commit -m 'Add amazing feature'`)
4. Push (`git push origin feature/amazing-feature`)
5. Pull Request 생성

## 📄 라이센스

MIT License - 자세한 내용은 [LICENSE](LICENSE) 파일 참조

## 🙏 감사

- [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot)
- [SQLAlchemy](https://www.sqlalchemy.org/)
- [APScheduler](https://apscheduler.readthedocs.io/)
- [BeautifulSoup](https://www.crummy.com/software/BeautifulSoup/)

---

Made with ❤️ for smart shoppers
