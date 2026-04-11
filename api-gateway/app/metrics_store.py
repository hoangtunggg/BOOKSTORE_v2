import threading


_LOCK = threading.Lock()
_STATE = {
    'auth': {
        'success': 0,
        'failure': 0,
    },
    'routing': {
        'requests_total': 0,
        'error_total': 0,
        'latency_ms_total': 0.0,
    },
    'downstream': {},
}


def _ensure_service(service_name):
    if service_name not in _STATE['downstream']:
        _STATE['downstream'][service_name] = {
            'calls': 0,
            'errors': 0,
            'latency_ms_total': 0.0,
        }
    return _STATE['downstream'][service_name]


def record_auth(is_success):
    with _LOCK:
        if is_success:
            _STATE['auth']['success'] += 1
        else:
            _STATE['auth']['failure'] += 1


def record_routing(status_code, latency_ms):
    with _LOCK:
        _STATE['routing']['requests_total'] += 1
        _STATE['routing']['latency_ms_total'] += float(latency_ms)
        if int(status_code) >= 500:
            _STATE['routing']['error_total'] += 1


def record_downstream(service_name, status_code, latency_ms):
    with _LOCK:
        bucket = _ensure_service(service_name)
        bucket['calls'] += 1
        bucket['latency_ms_total'] += float(latency_ms)
        if int(status_code) >= 400:
            bucket['errors'] += 1


def snapshot():
    with _LOCK:
        routing_calls = _STATE['routing']['requests_total']
        routing_avg = (
            _STATE['routing']['latency_ms_total'] / routing_calls if routing_calls else 0.0
        )

        downstream = {}
        for name, data in _STATE['downstream'].items():
            calls = data['calls']
            downstream[name] = {
                **data,
                'avg_latency_ms': (data['latency_ms_total'] / calls) if calls else 0.0,
            }

        return {
            'auth': dict(_STATE['auth']),
            'routing': {
                **_STATE['routing'],
                'avg_latency_ms': routing_avg,
            },
            'downstream': downstream,
        }
