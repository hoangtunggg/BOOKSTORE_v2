# DDD Service Template

## Mục tiêu
Template chuẩn để mọi service tuân thủ DDD theo cùng cấu trúc và nguyên tắc.

## Cấu trúc bắt buộc
```text
service/
├── app/
│   ├── domain/
│   │   ├── entities/
│   │   ├── value_objects/
│   │   ├── aggregates/
│   │   ├── domain_events/
│   │   └── services/
│   ├── application/
│   │   ├── commands/
│   │   ├── queries/
│   │   ├── dto/
│   │   └── handlers/
│   ├── infrastructure/
│   │   ├── persistence/
│   │   ├── clients/
│   │   └── message_broker/
│   ├── interfaces/
│   │   ├── http/
│   │   └── events/
│   ├── models.py
│   ├── serializers.py
│   ├── views.py
│   └── urls.py
└── <service_name>/
    ├── settings.py
    └── urls.py
```

## Quy tắc
- Domain không phụ thuộc framework/ORM trực tiếp.
- Business rules nằm trong Aggregate/Domain Service.
- Không gọi external IO trong domain layer.
- API layer chỉ orchestration + mapping DTO.
