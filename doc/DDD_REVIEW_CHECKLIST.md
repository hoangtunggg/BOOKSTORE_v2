# DDD Review Checklist

- [ ] Aggregate root kiểm soát invariant chính.
- [ ] Không có truy cập DB trực tiếp trong domain layer.
- [ ] Value object không mutable.
- [ ] Command/Query tách biệt rõ trong application layer.
- [ ] Domain event được khai báo rõ và idempotent khi consume.
- [ ] Không để business logic trong serializer/controller.
- [ ] API contract có versioning và backward compatibility.
- [ ] Service có health endpoint.
