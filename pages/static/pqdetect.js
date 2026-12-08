(function (root) {
  "use strict";

  var PRECOMPILES = new Map([
    [0x01n, "ecrecover"], [0x05n, "modexp"], [0x06n, "bn254-add"], [0x07n, "bn254-mul"],
    [0x08n, "bn254-pairing"], [0x0an, "kzg-point-evaluation"], [0x0bn, "bls12-381-g1-add"],
    [0x0cn, "bls12-381-g1-msm"], [0x0dn, "bls12-381-g2-add"], [0x0en, "bls12-381-g2-msm"],
    [0x0fn, "bls12-381-pairing"], [0x10n, "bls12-381-map-fp-to-g1"],
    [0x11n, "bls12-381-map-fp2-to-g2"], [0x100n, "p256verify"]
  ]);

  var SELECTORS = new Map([
    [0x1626ba7e, "isValidSignature(bytes32,bytes)"],
    [0x20c13b0b, "isValidSignature(bytes,bytes)"],
    [0xd505accf, "permit(address,address,uint256,uint256,uint8,bytes32,bytes32)"],
    [0x19822f7c, "validateUserOp (EntryPoint v0.7)"],
    [0x3a871cdd, "validateUserOp (EntryPoint v0.6)"]
  ]);

  var PROXY_SLOTS = new Map([
    [0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbcn, "eip1967"],
    [0xa3f0ad74e5423aebfd80d3ef4346578335a9a72aeaee59ff6cb3582b35133d50n, "eip1967-beacon"],
    [0xc5f16f0fcc639fa48a6947836d9850f504798523bf8c9a3a87d5876cf622bcf7n, "eip1822"],
    [0x7050c9e0f4ca769c69bd3a8ef740bc37934f8e2c036e5a723fd8ee048ed3f8c3n, "zeppelinos"]
  ]);

  var CALLS = { 0xf1: "CALL", 0xf2: "CALLCODE", 0xf4: "DELEGATECALL", 0xfa: "STATICCALL" };

  var ARITY = {};
  [
    [0x00, 0, 0], [0x01, 2, 1], [0x02, 2, 1], [0x03, 2, 1], [0x04, 2, 1], [0x05, 2, 1], [0x06, 2, 1],
    [0x07, 2, 1], [0x08, 3, 1], [0x09, 3, 1], [0x0a, 2, 1], [0x0b, 2, 1],
    [0x10, 2, 1], [0x11, 2, 1], [0x12, 2, 1], [0x13, 2, 1], [0x14, 2, 1], [0x15, 1, 1], [0x16, 2, 1],
    [0x17, 2, 1], [0x18, 2, 1], [0x19, 1, 1], [0x1a, 2, 1], [0x1b, 2, 1], [0x1c, 2, 1], [0x1d, 2, 1],
    [0x20, 2, 1],
    [0x30, 0, 1], [0x31, 1, 1], [0x32, 0, 1], [0x33, 0, 1], [0x34, 0, 1], [0x35, 1, 1], [0x36, 0, 1],
    [0x37, 3, 0], [0x38, 0, 1], [0x39, 3, 0], [0x3a, 0, 1], [0x3b, 1, 1], [0x3c, 4, 0], [0x3d, 0, 1],
    [0x3e, 3, 0], [0x3f, 1, 1],
    [0x40, 1, 1], [0x41, 0, 1], [0x42, 0, 1], [0x43, 0, 1], [0x44, 0, 1], [0x45, 0, 1], [0x46, 0, 1],
    [0x47, 0, 1], [0x48, 0, 1], [0x49, 1, 1], [0x4a, 0, 1],
    [0x50, 1, 0], [0x51, 1, 1], [0x52, 2, 0], [0x53, 2, 0], [0x54, 1, 1], [0x55, 2, 0], [0x56, 1, 0],
    [0x57, 2, 0], [0x58, 0, 1], [0x59, 0, 1], [0x5a, 0, 1], [0x5b, 0, 0], [0x5c, 1, 1], [0x5d, 2, 0],
    [0x5e, 3, 0], [0x5f, 0, 1],
    [0xa0, 2, 0], [0xa1, 3, 0], [0xa2, 4, 0], [0xa3, 5, 0], [0xa4, 6, 0],
    [0xf0, 3, 1], [0xf1, 7, 1], [0xf2, 7, 1], [0xf3, 2, 0], [0xf4, 6, 1], [0xf5, 4, 1], [0xfa, 6, 1],
    [0xfd, 2, 0], [0xfe, 0, 0], [0xff, 1, 0]
  ].forEach(function (a) { ARITY[a[0]] = [a[1], a[2]]; });
  var ENDS = { 0x00: 1, 0x56: 1, 0x57: 1, 0xf3: 1, 0xfd: 1, 0xfe: 1, 0xff: 1 };

  var MINIMAL_PROXY = /^(?:363d3d373d3d3d363d73|365f5f375f5f365f73)([0-9a-f]{40})5af43d/;
  var SAFE_MASTER_COPY = 0xa619486en << 224n;

  function bytesOf(h) {
    var out = new Uint8Array(h.length >> 1);
    for (var i = 0; i < out.length; i++) out[i] = parseInt(h.substr(2 * i, 2), 16);
    return out;
  }

  function disassemble(code, hex) {
    var out = [], i = 0, n = code.length;
    while (i < n) {
      var op = code[i];
      if (op >= 0x60 && op <= 0x7f) {
        var size = op - 0x5f;
        var arg = hex.substr(2 * (i + 1), 2 * size);
        while (arg.length < 2 * size) arg += "0";
        out.push({ pc: i, op: op, arg: BigInt("0x" + arg) });
        i += 1 + size;
      } else {
        out.push({ pc: i, op: op, arg: null });
        i += 1;
      }
    }
    return out;
  }

  function blocks(instrs) {
    var out = [], cur = [];
    for (var k = 0; k < instrs.length; k++) {
      var ins = instrs[k];
      if (ins.op === 0x5b && cur.length) { out.push(cur); cur = []; }
      cur.push(ins);
      var defined = ARITY[ins.op] !== undefined || (ins.op >= 0x5f && ins.op <= 0x9f);
      if (ENDS[ins.op] || !defined) { out.push(cur); cur = []; }
    }
    if (cur.length) out.push(cur);
    return out;
  }

  function jumpdests(instrs) {
    var s = new Set();
    instrs.forEach(function (i) { if (i.op === 0x5b) s.add(BigInt(i.pc)); });
    return s;
  }

  function keeper(dests) {
    return function (v) {
      if (v === null || dests.has(v) || PRECOMPILES.has(v) || (v & (v + 1n)) === 0n) return v;
      return null;
    };
  }

  function need(stack, n) {
    if (stack.length < n) {
      var pad = new Array(n - stack.length).fill(null);
      stack.unshift.apply(stack, pad);
    }
  }

  function run(block, stack, found, keep) {
    for (var k = 0; k < block.length; k++) {
      var ins = block[k], op = ins.op;
      if (op >= 0x5f && op <= 0x7f) {
        stack.push(keep(op === 0x5f ? 0n : ins.arg));
      } else if (op >= 0x80 && op <= 0x8f) {
        var d = op - 0x7f;
        need(stack, d);
        stack.push(stack[stack.length - d]);
      } else if (op >= 0x90 && op <= 0x9f) {
        var s = op - 0x8f;
        need(stack, s + 1);
        var top = stack.length - 1, t = stack[top];
        stack[top] = stack[top - s];
        stack[top - s] = t;
      } else if (ARITY[op] !== undefined) {
        var pops = ARITY[op][0], pushes = ARITY[op][1];
        need(stack, pops);
        if (CALLS[op]) {
          var addr = stack[stack.length - 2];
          if (addr !== null && PRECOMPILES.has(addr)) {
            found.push({ pc: ins.pc, opcode: CALLS[op], address: Number(addr), precompile: PRECOMPILES.get(addr) });
          }
        }
        if (op === 0x56) return { targets: [stack.pop()], falls: false };
        if (op === 0x57) {
          var target = stack.pop();
          stack.pop();
          return { targets: [target], falls: true };
        }
        var args = pops ? stack.splice(stack.length - pops, pops) : [];
        if (pushes) {
          var value = null;
          if ((op === 0x16 || op === 0x17) && args.indexOf(null) < 0) {
            var a = args[args.length - 1], b = args[args.length - 2];
            value = keep(op === 0x16 ? (a & b) : (a | b));
          }
          stack.push(value);
        }
        if (ENDS[op]) return { targets: [], falls: false };
      } else {
        return { targets: [], falls: false };
      }
    }
    return { targets: [], falls: true };
  }

  function stateKey(start, stack) {
    var parts = new Array(stack.length);
    for (var i = 0; i < stack.length; i++) parts[i] = stack[i] === null ? "" : stack[i].toString(36);
    return start + "|" + stack.length + "|" + parts.join(",");
  }

  function explore(instrs, budget) {
    var bl = blocks(instrs);
    var byStart = new Map(), nxt = new Map();
    bl.forEach(function (b, i) {
      byStart.set(b[0].pc, b);
      if (i + 1 < bl.length) nxt.set(b[0].pc, bl[i + 1][0].pc);
    });
    var dests = jumpdests(instrs);
    var keep = keeper(dests);
    var found = new Map();
    var seen = new Set();
    var work = byStart.has(0) ? [[0, []]] : [];
    var head = 0, steps = 0, blind = false;
    while (head < work.length) {
      var item = work[head++];
      var start = item[0], st = item[1];
      var key = stateKey(start, st);
      if (seen.has(key)) continue;
      if (steps >= budget) return { calls: Array.from(found.values()), finished: false, complete: false };
      seen.add(key);
      steps += 1;
      var stack = st.slice();
      var calls = [];
      var r = run(byStart.get(start), stack, calls, keep);
      calls.forEach(function (c) { if (!found.has(c.pc)) found.set(c.pc, c); });
      if (stack.length > 1024) continue;
      for (var i = 0; i < r.targets.length; i++) {
        var t = r.targets[i];
        if (t === null) blind = true;
        else if (dests.has(t)) work.push([Number(t), stack]);
      }
      if (r.falls && nxt.has(start)) work.push([nxt.get(start), stack]);
      if (head > 65536) { work = work.slice(head); head = 0; }
    }
    return { calls: Array.from(found.values()), finished: true, complete: !blind };
  }

  function byPc(a, b) { return a.pc - b.pc; }

  function analyse(codeHex, budget) {
    if (budget === undefined) budget = 20000;
    var h = codeHex.slice(0, 2).toLowerCase() === "0x" ? codeHex.slice(2) : codeHex;
    h = h.toLowerCase();
    if (h.length % 2 || /[^0-9a-f]/.test(h)) throw new Error("not hex bytecode");
    var code = bytesOf(h);
    var f = { size: code.length, calls: [], selectors: new Map(), proxy: null, implementation: null,
              delegatecall: false, selfdestruct: false, explored: null, complete: null, unreached: [] };
    var m = MINIMAL_PROXY.exec(h);
    if (m && code.length <= 64) {
      f.proxy = "eip1167";
      f.implementation = "0x" + m[1];
      return f;
    }
    var instrs = disassemble(code, h);
    var hasSafeConstant = false;
    for (var i = 0; i < instrs.length; i++) {
      var ins = instrs[i];
      if (ins.op === 0x63 && SELECTORS.has(Number(ins.arg))) {
        var sel = Number(ins.arg);
        var n1 = i + 1 < instrs.length ? instrs[i + 1].op : null;
        var n2 = i + 2 < instrs.length ? instrs[i + 2].op : null;
        var kind = (n1 === 0x14 || (n1 !== null && n1 >= 0x80 && n1 <= 0x9f && n2 === 0x14)) ? "dispatch" : "use";
        if (f.selectors.get(sel) !== "dispatch") f.selectors.set(sel, kind);
      } else if (ins.op === 0x7f && PROXY_SLOTS.has(ins.arg) && f.proxy === null) {
        f.proxy = PROXY_SLOTS.get(ins.arg);
      } else if (ins.op === 0xf4) {
        f.delegatecall = true;
      } else if (ins.op === 0xff) {
        f.selfdestruct = true;
      }
      if (ins.op === 0x7f && ins.arg === SAFE_MASTER_COPY) hasSafeConstant = true;
    }
    var keep = keeper(jumpdests(instrs));
    var local = new Map();
    blocks(instrs).forEach(function (b) {
      var found = [];
      run(b, [], found, keep);
      found.forEach(function (c) { local.set(c.pc, c); });
    });
    var reached = new Map();
    var complete = false;
    if (budget) {
      var e = explore(instrs, budget);
      e.calls.forEach(function (c) { reached.set(c.pc, c); });
      f.explored = e.finished;
      complete = e.complete;
    }
    f.complete = complete;
    var all;
    if (f.explored && complete) {
      all = reached;
      local.forEach(function (c, pc) { if (!reached.has(pc)) f.unreached.push(c); });
      f.unreached.sort(byPc);
    } else {
      all = new Map(local);
      reached.forEach(function (c, pc) { all.set(pc, c); });
    }
    f.calls = Array.from(all.values()).sort(byPc);
    if (f.proxy === null && f.delegatecall && code.length < 400 && hasSafeConstant) f.proxy = "safe";
    return f;
  }

  var api = { analyse: analyse, PRECOMPILES: PRECOMPILES, SELECTORS: SELECTORS, PROXY_SLOTS: PROXY_SLOTS };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.PQDetect = api;
})(this);
