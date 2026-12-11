// JSON requests to the lab server with Node's plain http module. Node's fetch (undici) can
// fail an internal assertion ("!this.paused") on the large HTTP/1.0 answers of the Python
// standard-library server, so the acceptance checks use this instead.
const http = require("http");

function call(method, url, body) {
  return new Promise((resolve, reject) => {
    const data = body === undefined ? null : Buffer.from(JSON.stringify(body));
    const headers = data ? {"Content-Type": "application/json", "Content-Length": data.length} : {};
    const req = http.request(url, {method, headers}, res => {
      const chunks = [];
      res.on("data", c => chunks.push(c));
      res.on("end", () => {
        try { resolve(JSON.parse(Buffer.concat(chunks).toString("utf8"))); } catch (e) { reject(e); }
      });
    });
    req.on("error", reject);
    if (data) req.write(data);
    req.end();
  });
}

module.exports = {getJSON: url => call("GET", url), postJSON: (url, body) => call("POST", url, body)};
