[Trang chủ](../README.md) / [Cài đặt và sao lưu](installation.md)

# Nhận và cập nhật bộ công cụ bằng Git

## Lần đầu

Chạy lệnh sau để clone bộ công cụ từ GitHub.

```bash
git clone https://github.com/dongduonglabs/ai-video-production.git
```

Mở thư mục vừa clone trong Codex và chạy `$setup`, hoặc trong Claude Code và chạy `/setup`. Xem hướng dẫn cho [macOS](installation.md#macos) và [Windows 11](installation.md#windows-11).

## Cập nhật

Trong thư mục đã clone, chạy `git status -sb`. Nếu đang ở `main` và không có chỉnh sửa riêng trên các tệp Git theo dõi, chạy lệnh sau.

```bash
git pull --ff-only
```

Chạy lại setup nếu ghi chú phát hành yêu cầu. Nếu bạn đã sửa tệp dùng chung như `01_Brand/brand.md`, lưu phần tùy chỉnh trước khi cập nhật. Xem [cài đặt và sao lưu](installation.md#sao-lưu-và-chuyển-máy) để chuyển tập, video xuất và tài nguyên cá nhân.
