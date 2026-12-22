// Run only against the loopback preview ports. Each client waits for its response.
const http = require('node:http');
const os = require('node:os');
const port = Number(process.argv[2]);
if (![18932, 18942, 18952, 18953, 18963, 18964, 18965, 18966].includes(port)) throw Error('Expected a local preview port');
const seconds = Number(process.argv[4] || 0);
if (!Number.isInteger(seconds) || seconds < 0 || seconds > 120) throw Error('Invalid duration');
const limit = Number(process.argv[3] || 500);
if (![25, 50, 100, 250, 500].includes(limit)) throw Error('Invalid client limit');
const agent = new http.Agent({keepAlive: true, maxSockets: 500});
const paths = ['/', '/news/', '/counties/', '/about/'];

function read(i) {
    return new Promise(resolve => {
        const start = performance.now();
        const request = http.get({
            host: '127.0.0.1', port, agent, path: paths[i % paths.length],
            headers: {'accept-encoding': 'gzip', 'x-forwarded-proto': 'https'}
        }, response => {
            let bytes = 0;
            response.on('data', chunk => { bytes += chunk.length; });
            response.on('error', error => resolve({error: error.code || 'response'}));
            response.on('end', () => resolve(response.statusCode === 200 && bytes > 500
                ? {ms: performance.now() - start, hit: response.headers['x-preview-cache'] === 'HIT'}
                : {error: 'HTTP ' + response.statusCode + ', bytes ' + bytes}));
        });
        request.setTimeout(5000, () => request.destroy());
        request.on('error', error => resolve({error: error.code || 'request'}));
    });
}

async function ramp() {
    for (let i = 0; i < paths.length; i++) {
        if ((await read(i)).error) throw Error('Warmup failed for ' + paths[i]);
    }
    for (const clients of [25, 50, 100, 250, 500]) {
        if (clients > limit) break;
        const times = [], failures = {};
        let errors = 0, hits = 0, free = os.freemem();
        if (free < 1e9) throw Error('Less than 1 GB free memory');
        const start = performance.now();
        await Promise.all(Array.from({length: clients}, async (_, i) => {
            const count = Math.max(2, Math.ceil(400 / clients));
            for (let j = 0; seconds ? performance.now() - start < seconds * 1000 : j < count; j++) {
                const result = await read(i + j);
                if (!result.error) {
                    times.push(result.ms);
                    if (result.hit) hits++;
                } else {
                    errors++;
                    failures[result.error] = (failures[result.error] || 0) + 1;
                }
                free = Math.min(free, os.freemem());
                if (errors > 3 || free < 8e8) break;
            }
        }));
        times.sort((a, b) => a - b);
        const percentile = q => Math.round(times[Math.ceil(q * times.length) - 1]);
        const rps = Math.round(times.length * 1000 / (performance.now() - start));
        console.log(JSON.stringify({clients, ok: times.length, hits, errors, failures, rps,
            p50: percentile(.5), p95: percentile(.95), p99: percentile(.99),
            minFreeMB: Math.round(free / 1e6)}));
        if (errors || percentile(.95) > 1000 || free < 1e9) {
            process.exitCode = 1;
            break;
        }
        await new Promise(resolve => setTimeout(resolve, 1500));
    }
}

ramp().finally(() => agent.destroy());
