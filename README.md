# casterpy

애플 팟캐스트 수준의 UX를 목표로 하는 크로스플랫폼 데스크톱 팟캐스트 플레이어.

## 개발 환경 설정

```bash
# 의존성 설치
uv sync --dev
```

## 실행

```bash
uv run casterpy
```

## 테스트

```bash
# 전체 테스트
uv run pytest

# 커버리지 포함
uv run pytest --cov=src/casterpy --cov-report=term-missing
```

## Tailwind CSS 빌드

Tailwind CSS는 독립 실행형 CLI로 빌드한다. 패키징 전에 반드시 실행할 것.

```bash
# CLI 다운로드 (최초 1회)
# macOS
curl -sLO https://github.com/tailwindlabs/tailwindcss/releases/latest/download/tailwindcss-macos-arm64
chmod +x tailwindcss-macos-arm64 && mv tailwindcss-macos-arm64 tailwindcss

# Linux
curl -sLO https://github.com/tailwindlabs/tailwindcss/releases/latest/download/tailwindcss-linux-x64
chmod +x tailwindcss-linux-x64 && mv tailwindcss-linux-x64 tailwindcss

# CSS 빌드 (프로덕션)
./tailwindcss -i src/casterpy/frontend/css/input.css -o src/casterpy/frontend/css/output.css --minify

# CSS 빌드 (개발 — watch 모드)
./tailwindcss -i src/casterpy/frontend/css/input.css -o src/casterpy/frontend/css/output.css --watch
```

## 패키징 (cx_Freeze)

각 플랫폼에서 해당 명령을 실행한다.

### macOS

```bash
# .app + .dmg 생성
uv run cxfreeze bdist_dmg

# 결과: build/casterpy-1.0.0.dmg
```

### Windows

```bash
# .msi 인스톨러 생성
uv run cxfreeze bdist_msi

# 결과: build/casterpy-1.0.0-win64.msi
```

### Linux

```bash
# AppImage 생성
uv run cxfreeze bdist_appimage

# .deb 패키지 생성 (Debian/Ubuntu)
uv run cxfreeze bdist_deb

# .rpm 패키지 생성 (Fedora/RHEL)
uv run cxfreeze bdist_rpm
```
