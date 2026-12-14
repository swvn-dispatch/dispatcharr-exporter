"""Raw snapshots captured from Stream Usage _publish at d2ff0ac and a2ab7d2."""

# Repeated labels are expanded when loaded to preserve the exact raw bytes.
PAYLOADS = {
    'legacy': (
        b'{"v":1,"generated":1794182400,"last_poll":1794182400,"totals":{"out":300,"in":100},'
        b'"periods":{"hour":{"out":300,"in":100},"today":{"out":300,"in":100},"week":{"out":300,'
        b'"in":100},"month":{"out":300,"in":100}},"users":{"out":[{"username":"viewer",'
        b'"bytes":300}],"in":[]},"channels":{"out":[{"channel":"News","bytes":300}],'
        b'"in":[{"channel":"News","bytes":100}]}}'
    ),
    'pace': (
        b'{"v":1,"generated":1794182400,"last_poll":1794182400,"totals":{"out":300,"in":100,'
        b'"watch":60},"periods":{"hour":{"out":300,"in":100},"today":{"out":300,"in":100},'
        b'"week":{"out":300,"in":100},"month":{"out":300,"in":100}},'
        b'"users":{"out":[{"username":"viewer","bytes":300}],"in":[],"watch":[{"username":"viewer",'
        b'"seconds":60}]},"channels":{"out":[{"channel":"News","bytes":300}],'
        b'"in":[{"channel":"News","bytes":100}],"watch":[{"channel":"News","seconds":60}]},'
        b'"cap":{"limit_bytes":1000,"warn_bytes":800,"used_bytes":400,"percent":40.0,'
        b'"projected_bytes":1500,"state":"pace","state_code":1}}'
    ),
    'null_projection': (
        b'{"v":1,"generated":1793494800,"last_poll":1793494800,"totals":{"out":300,"in":100,'
        b'"watch":60},"periods":{"hour":{"out":300,"in":100},"today":{"out":300,"in":100},'
        b'"week":{"out":300,"in":100},"month":{"out":300,"in":100}},'
        b'"users":{"out":[{"username":"viewer","bytes":300}],"in":[],"watch":[{"username":"viewer",'
        b'"seconds":60}]},"channels":{"out":[{"channel":"News","bytes":300}],'
        b'"in":[{"channel":"News","bytes":100}],"watch":[{"channel":"News","seconds":60}]},'
        b'"cap":{"limit_bytes":1000,"warn_bytes":800,"used_bytes":400,"percent":40.0,'
        b'"projected_bytes":null,"state":"ok","state_code":0}}'
    ),
    'warn_70': (
        b'{"v":1,"generated":1796083199,"last_poll":1796083199,"totals":{"out":800,"in":0,'
        b'"watch":0},"periods":{"hour":{"out":800,"in":0},"today":{"out":800,"in":0},'
        b'"week":{"out":800,"in":0},"month":{"out":800,"in":0}},"users":{"out":[],"in":[],'
        b'"watch":[]},"channels":{"out":[{"channel":"News","bytes":800}],"in":[],"watch":[]},'
        b'"cap":{"limit_bytes":1000,"warn_bytes":700,"used_bytes":800,"percent":80.0,'
        b'"projected_bytes":800,"state":"warn","state_code":2}}'
    ),
    'warn_90': (
        b'{"v":1,"generated":1796083199,"last_poll":1796083199,"totals":{"out":800,"in":0,'
        b'"watch":0},"periods":{"hour":{"out":800,"in":0},"today":{"out":800,"in":0},'
        b'"week":{"out":800,"in":0},"month":{"out":800,"in":0}},"users":{"out":[],"in":[],'
        b'"watch":[]},"channels":{"out":[{"channel":"News","bytes":800}],"in":[],"watch":[]},'
        b'"cap":{"limit_bytes":1000,"warn_bytes":900,"used_bytes":800,"percent":80.0,'
        b'"projected_bytes":800,"state":"ok","state_code":0}}'
    ),
    'over': (
        b'{"v":1,"generated":1794182400,"last_poll":1794182400,"totals":{"out":1000,"in":0,'
        b'"watch":0},"periods":{"hour":{"out":1000,"in":0},"today":{"out":1000,"in":0},'
        b'"week":{"out":1000,"in":0},"month":{"out":1000,"in":0}},"users":{"out":[],"in":[],'
        b'"watch":[]},"channels":{"out":[{"channel":"News","bytes":1000}],"in":[],"watch":[]},'
        b'"cap":{"limit_bytes":1000,"warn_bytes":800,"used_bytes":1000,"percent":100.0,'
        b'"projected_bytes":3750,"state":"over","state_code":3}}'
    ),
    'watch_lists_dropped': (
        b'{"v":1,"generated":1794182400,"last_poll":1794182400,"totals":{"out":10,"in":10,'
        b'"watch":10},"periods":{"hour":{"out":10,"in":10},"today":{"out":10,"in":10},'
        b'"week":{"out":10,"in":10},"month":{"out":10,"in":10}},"users":{"out":[],"in":[]},'
        b'"channels":{"out":[{"channel":"'
        + b"x" * 31000
        + b'","bytes":10}],"in":[{"channel":"'
        + b"x" * 31000
        + b'","bytes":10}]},"cap":{"limit_bytes":1000,"warn_bytes":800,"used_bytes":20,"percent":2.0,'
        b'"projected_bytes":75,"state":"ok","state_code":0}}'
    ),
    'at_limit': (
        b'{"v":1,"generated":1794182400,"last_poll":1794182400,"totals":{"out":1,"in":0,"watch":0},'
        b'"periods":{"hour":{"out":1,"in":0},"today":{"out":1,"in":0},"week":{"out":1,"in":0},'
        b'"month":{"out":1,"in":0}},"users":{"out":[],"in":[]},"channels":{"out":[{"channel":"'
        + b"x" * 65135
        + b'","bytes":1}],"in":[]},"cap":{"limit_bytes":1000,"warn_bytes":800,"used_bytes":1,'
        b'"percent":0.1,"projected_bytes":3,"state":"ok","state_code":0}}'
    ),
    'cap_dropped': (
        b'{"v":1,"generated":1794182400,"last_poll":1794182400,"totals":{"out":1,"in":0},'
        b'"periods":{"hour":{"out":1,"in":0},"today":{"out":1,"in":0},"week":{"out":1,"in":0},'
        b'"month":{"out":1,"in":0}},"users":{"out":[],"in":[]},"channels":{"out":[{"channel":"'
        + b"x" * 65136
        + b'","bytes":1}],"in":[]}}'
    ),
    'over_limit': (
        b'{"v":1,"generated":1794182400,"last_poll":1794182400,"totals":{"out":1,"in":0},'
        b'"periods":{"hour":{"out":1,"in":0},"today":{"out":1,"in":0},"week":{"out":1,"in":0},'
        b'"month":{"out":1,"in":0}},"users":{"out":[],"in":[]},"channels":{"out":[{"channel":"'
        + b"x" * 65267
        + b'","bytes":1}],"in":[]}}'
    ),
}
