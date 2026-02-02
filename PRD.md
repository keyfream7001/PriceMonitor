# Product Requirements Document (PRD)
# 가격 모니터링 봇 (Price Monitor Bot)

## 1. 개요

### 1.1 제품명
**Price Monitor Bot** - 쇼핑몰 가격 추적 텔레그램 봇

### 1.2 목적
사용자가 관심있는 상품의 가격 변동을 자동으로 추적하고, 가격 하락 시 즉시 알림을 받을 수 있는 서비스 제공

### 1.3 타겟 사용자
- 특정 상품의 최저가를 기다리는 소비자
- 가격 비교를 자주 하는 알뜰 쇼핑족
- 해외 직구 제품 가격 추적이 필요한 사용자

---

## 2. 핵심 기능

### 2.1 상품 등록 및 관리

| 기능 | 설명 | 우선순위 |
|------|------|----------|
| URL 등록 | 쇼핑몰 URL 입력으로 상품 등록 | P0 |
| 자동 정보 추출 | 상품명, 가격, 이미지 자동 스크래핑 | P0 |
| 상품 목록 조회 | 등록된 상품 목록 확인 | P0 |
| 상품 삭제 | 추적 중단 및 삭제 | P1 |

### 2.2 가격 추적

| 기능 | 설명 | 우선순위 |
|------|------|----------|
| 주기적 가격 체크 | 1시간마다 자동 가격 확인 | P0 |
| 가격 히스토리 저장 | 모든 가격 변동 기록 | P0 |
| 수동 가격 확인 | 즉시 가격 체크 명령 | P1 |

### 2.3 알림 시스템

| 기능 | 설명 | 우선순위 |
|------|------|----------|
| 가격 하락 알림 | 5% 이상 하락 시 알림 | P0 |
| 목표가 알림 | 설정한 가격 이하 도달 시 알림 | P0 |
| 역대 최저가 알림 | 최저가 갱신 시 강조 알림 | P1 |

### 2.4 데이터 시각화

| 기능 | 설명 | 우선순위 |
|------|------|----------|
| 가격 변동 차트 | 30일간 가격 추이 그래프 | P1 |
| 가격 통계 | 최저/최고/평균 가격 표시 | P1 |

---

## 3. 지원 쇼핑몰

### 3.1 MVP 지원
| 쇼핑몰 | 지역 | 스크래핑 방식 |
|--------|------|---------------|
| 쿠팡 | 한국 | HTTP + BeautifulSoup |
| 네이버 쇼핑/스마트스토어 | 한국 | HTTP + BeautifulSoup |
| 아마존 | 글로벌 | HTTP + BeautifulSoup |

### 3.2 향후 확장 예정
- 11번가
- G마켓/옥션
- 알리익스프레스
- 이베이

---

## 4. 기술 스택

### 4.1 백엔드
- **언어**: Python 3.11+
- **봇 프레임워크**: python-telegram-bot 20.x
- **스크래핑**: httpx, BeautifulSoup, fake-useragent
- **스케줄링**: APScheduler

### 4.2 데이터베이스
- **DB**: SQLite (aiosqlite)
- **ORM**: SQLAlchemy 2.0 (async)

### 4.3 시각화
- **차트**: Matplotlib

---

## 5. 데이터 모델

### 5.1 User (사용자)
```
- id: Primary Key
- telegram_id: Telegram 사용자 ID
- username: 사용자명
- created_at: 가입일시
```

### 5.2 Product (상품)
```
- id: Primary Key
- user_id: Foreign Key -> User
- url: 상품 URL
- platform: 쇼핑몰 (coupang/naver/amazon)
- name: 상품명
- current_price: 현재 가격
- lowest_price: 최저가
- highest_price: 최고가
- target_price: 목표가
- is_active: 활성 상태
- last_checked: 마지막 확인 시간
```

### 5.3 PriceHistory (가격 기록)
```
- id: Primary Key
- product_id: Foreign Key -> Product
- price: 가격
- recorded_at: 기록 시간
```

---

## 6. 텔레그램 명령어

| 명령어 | 설명 | 예시 |
|--------|------|------|
| `/start` | 봇 시작 및 사용법 안내 | `/start` |
| `/help` | 도움말 | `/help` |
| `/add <URL>` | 상품 등록 | `/add https://coupang.com/...` |
| `/list` | 내 상품 목록 | `/list` |
| `/check <ID>` | 가격 즉시 확인 | `/check 1` |
| `/target <ID> <가격>` | 목표가 설정 | `/target 1 50000` |
| `/chart <ID>` | 가격 차트 | `/chart 1` |
| `/delete <ID>` | 상품 삭제 | `/delete 1` |

---

## 7. 비기능 요구사항

### 7.1 성능
- 가격 체크 응답: 30초 이내
- 동시 추적 상품: 사용자당 최대 50개

### 7.2 안정성
- 스크래핑 실패 시 재시도 (최대 3회)
- 오류 로깅 및 모니터링

### 7.3 보안
- 사용자 데이터 분리
- API 토큰 환경 변수 관리

---

## 8. 제약사항 및 리스크

### 8.1 기술적 제약
- 쇼핑몰 HTML 구조 변경 시 스크래퍼 업데이트 필요
- 아마존 CAPTCHA 대응 한계

### 8.2 법적 고려
- 로봇 배제 표준 (robots.txt) 준수
- 과도한 요청 자제 (rate limiting)

---

## 9. 성공 지표 (KPI)

| 지표 | 목표 |
|------|------|
| 상품 등록 성공률 | 90% 이상 |
| 가격 스크래핑 성공률 | 85% 이상 |
| 알림 전송 성공률 | 99% 이상 |

---

## 10. 릴리즈 계획

### MVP (v1.0)
- [x] 기본 텔레그램 봇 인터페이스
- [x] 쿠팡, 네이버, 아마존 스크래퍼
- [x] 가격 저장 및 히스토리
- [x] 가격 하락 알림
- [x] 목표가 알림
- [x] 가격 차트

### v1.1 (향후)
- [ ] 웹 대시보드
- [ ] 추가 쇼핑몰 지원
- [ ] 카테고리별 최저가 알림
- [ ] 가격 예측 기능

---

## 11. 참고 자료

- [python-telegram-bot 문서](https://docs.python-telegram-bot.org/)
- [SQLAlchemy 2.0 문서](https://docs.sqlalchemy.org/)
- [APScheduler 문서](https://apscheduler.readthedocs.io/)
