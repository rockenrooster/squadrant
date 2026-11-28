// docs/WEB.md: co-op in the browser build. Runs inside squadrant.js before the game (emcc --pre-js), beside web/pre.js.
//
// A browser cannot send the game's UDP. Here ENet's datagrams (src/net/wire.cpp hands them over) travel on WebRTC data channels,
// unordered and never resent: a datagram arrives or is lost, as on UDP, and ENet resends what has to arrive. The pages find each
// other through a matchmaker, one of two:
//
// - The site's room server (web/netlify/coop_core.mjs: scripts/serve_web.mjs on the PC, a Netlify function on Netlify): a host
//   opens a room and is given its code; its beacon (the 34 bytes a host broadcasts on Wi-Fi, src/net/lobby.cpp) is listed for every
//   page with the join screen open; a joiner leaves its offer under the code, the host's next call takes it and answers.
// - On GitHub Pages (static hosting, no room server; or any page with ?peer=1): PeerJS's free broker (web/peerjs.min.js, MIT,
//   web/peerjs.LICENSE.txt). A host takes the name squadrant-v1-room-<code> and, while one is free, a list name
//   squadrant-v1-list-<k> (k 0 to 7); the join screen holds a PeerJS link to each list name that answers and is sent the host's
//   beacon every 2 s; a joiner sends its offer to the room's name and the host answers on the same link.
//
// Either way the channel then opens straight between the two pages (STUN tells each page its address as the internet sees it),
// and nothing of the game passes through the matchmaker: it sees the rooms, the offers and the answers.
//
// Addresses: ENet knows its peers by address and port. A joiner's only peer is its host (whatever address its ENet sends to is the
// host's, and what arrives comes from there); a host gives each joiner's channel an address of its own while the page is open.
var SQNet = (() => {
  const API = '/api/coop';
  const ICE = [{ urls: ['stun:stun.l.google.com:19302', 'stun:stun.cloudflare.com:3478'] }];
  const CHANNEL = { negotiated: true, id: 0, ordered: false, maxRetransmits: 0 };
  const ALPHABET = '34679ACDFHJKMPQR';  // src/net/lobby.h kRoomAlphabet: four bits a symbol, the first symbol the highest
  const INBOX_MAX = 1024;      // datagrams waiting for the game (a page in the background stops reading: the newest are lost)
  const BUFFERED_MAX = 32768;  // bytes a channel may hold unsent before a datagram is dropped (a full link loses, as UDP does)
  const GATHER_MS = 2500;      // the page's addresses found by then go in its offer or answer (usually all of them, in 0.2 s)
  const LINGER_MS = 700;       // a closed room's or a left session's channels stay this long: ENet's goodbye gets out first
  const NAME = 'squadrant-v1-';  // PeerJS names (a new wire, a new prefix: old pages never meet new ones)
  const LISTS = 8;             // the list names a host may take, so the join screen can show it
  const PUSH_MS = 2000;        // a host's beacon to the join screens watching it, this often (and whenever it changes)
  const STALE_MS = 7000;       // a listed room not heard this long leaves the list

  const inbox = [];
  let host = null;     // the room this page holds
  let join = null;     // this page's channel to a room's host
  let browser = null;  // the join screen's list
  let nextPeer = 1;

  const codeText = (bits) => [12, 8, 4, 0].map((s) => ALPHABET[(bits >> s) & 15]).join('');
  const codeBits = (text) => [...text].reduce((v, c) => (v << 4) | ALPHABET.indexOf(c), 0);
  const toB64 = (bytes) => btoa(String.fromCharCode(...bytes));
  const fromB64 = (text) => Uint8Array.from(atob(text), (c) => c.charCodeAt(0));
  const say = (text) => console.log('SQUADRANT: co-op: ' + text);
  const closePc = (pc) => { try { pc.close(); } catch (e) { /* closed already */ } };
  const destroy = (pj) => { try { if (pj) pj.destroy(); } catch (e) { /* gone already */ } };
  const hasRtc = () => typeof RTCPeerConnection === 'function';
  // PeerJS instead of the room server: on GitHub Pages, or asked for with ?peer=1 (decided at the call: peerjs.min.js loads first)
  const viaPeer = () => typeof window === 'object' && !!window.peerjs &&
    (location.hostname.endsWith('.github.io') || /[?&]peer=1(&|$)/.test(location.search));
  const peerSays = (e) => {
    const t = e && e.type;
    if (t === 'peer-unavailable') return 'gone';
    if (t === 'network' || t === 'server-error' || t === 'socket-error' || t === 'socket-closed') return 'NO CONNECTION TO THE MATCHMAKER';
    if (t === 'browser-incompatible') return 'THIS BROWSER HAS NO WEBRTC: CO-OP NEEDS IT';
    return 'THE MATCHMAKER SAYS: ' + String(t || 'an error').toUpperCase();
  };

  function call(op, body) {
    return fetch(API, {
      method: 'POST',
      cache: 'no-store',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(Object.assign({ op }, body)),
    }).then((r) => r.json().catch(() => ({ error: 'HTTP ' + r.status })));
  }

  // A peer connection with the game's channel (both sides make it: negotiated, so it opens without a handshake of its own).
  function link(received) {
    const pc = new RTCPeerConnection({ iceServers: ICE });
    const dc = pc.createDataChannel('squadrant', CHANNEL);
    dc.binaryType = 'arraybuffer';
    dc.onmessage = (e) => {
      if (e.data instanceof ArrayBuffer && inbox.length < INBOX_MAX) received(new Uint8Array(e.data));
    };
    return { pc, dc };
  }
  // gone() once the connection has failed or closed (one that drops for a moment comes back by itself: ENet waits for it).
  function watch(pc, gone) {
    let done = false;
    const check = () => {
      const state = pc.connectionState || pc.iceConnectionState;
      if (!done && (state === 'failed' || state === 'closed')) {
        done = true;
        gone();
      }
    };
    pc.addEventListener('connectionstatechange', check);
    pc.addEventListener('iceconnectionstatechange', check);
  }
  function gathered(pc) {
    return new Promise((resolve) => {
      if (pc.iceGatheringState === 'complete') return resolve();
      const t = setTimeout(resolve, GATHER_MS);
      pc.addEventListener('icegatheringstatechange', () => {
        if (pc.iceGatheringState === 'complete') {
          clearTimeout(t);
          resolve();
        }
      });
    });
  }

  // ---- hosting: the room (its code and beacon), the joiners' offers answered

  function dropHost() {  // (a room still lingering after its close: its channels go now)
    if (!host) return;
    host.closed = true;
    clearTimeout(host.timer);
    clearTimeout(host.listTimer);
    host.peers.forEach((p) => closePc(p.pc));
    destroy(host.pj);
    destroy(host.list);
    host = null;
  }

  function hostOpen() {
    joinCancel();
    dropHost();
    const h = (host = {
      code: '', bits: 0, secret: '', failed: false, closed: false, timer: 0, beacon: null, peers: [], seen: new Set(),
      pj: null, list: null, listTimer: 0, watchers: [], pushed: 0,
    });
    h.noRtc = !hasRtc();
    if (h.noRtc) return say('this browser has no WebRTC: the room is not opened');
    if (viaPeer()) return peerHost(h, 0);
    const tick = () => {
      if (h.closed) return;
      const beat = h.code ? call('beat', { code: h.code, secret: h.secret, beacon: h.beacon ? toB64(h.beacon) : '' }) : call('host', {});
      beat
        .then((r) => {
          if (h.closed) return;
          if (r.error) throw new Error(r.error);
          if (!h.code) {
            h.code = r.code;
            h.secret = r.secret;
            h.bits = codeBits(r.code);
            say('room ' + h.code + ' is open');
          }
          (r.offers || []).forEach((o) =>
            accept(h, o, (sdp) => call('answer', { code: h.code, secret: h.secret, id: o.id, sdp }).then((a) => {
              if (a.error) throw new Error(a.error);
            })));
          h.failed = false;
        })
        .catch((e) => {
          if (!h.failed) say('the room server: ' + e.message);
          h.failed = true;
        })
        .then(() => {
          if (h.closed) return;
          const running = h.beacon && h.beacon[14] === 1;  // (the beacon's state byte: a run is on, nobody can join)
          h.timer = setTimeout(tick, !h.code || h.failed ? 3000 : running ? 10000 : 2000);
        });
    };
    tick();
  }

  // A room on PeerJS: a code of our own (a name already taken gives another), then a list name while one is free.
  function peerHost(h, tries) {
    if (h.closed) return;
    const bits = (Math.random() * 65536) | 0;
    const pj = (h.pj = new window.peerjs.Peer(NAME + 'room-' + codeText(bits)));
    pj.on('open', () => {
      if (h.closed || h.pj !== pj) return destroy(pj);
      h.code = codeText(bits);
      h.bits = bits;
      h.failed = false;
      say('room ' + h.code + ' is open');
      peerList(h, 0);
      // the beacon also goes out on a timer, so a host whose game loop stalls (a page in the background) stays listed
      if (!h.pushTimer) h.pushTimer = setInterval(() => (h.closed ? clearInterval(h.pushTimer) : pushBeacon(h, true)), PUSH_MS);
    });
    pj.on('connection', (c) => serve(h, c));
    pj.on('disconnected', () => {  // (the broker's link dropped; the joiners' links stay: back on the broker for new ones)
      if (!h.closed && h.pj === pj && !pj.destroyed) {
        try { pj.reconnect(); } catch (e) { /* the next try */ }
      }
    });
    pj.on('error', (e) => {
      if (h.closed || h.pj !== pj) return;
      if (e.type === 'unavailable-id' && tries < 8) {
        destroy(pj);
        return peerHost(h, tries + 1);
      }
      if (!h.code) {
        if (!h.failed) say('the matchmaker: ' + e.type);
        h.failed = true;
        destroy(pj);
        h.timer = setTimeout(() => peerHost(h, tries + 1), 3000);
      }
    });
  }

  // The lowest free list name (none free: asked again in 20 s, while the room is open).
  function peerList(h, k) {
    if (h.closed || h.list) return;
    if (k >= LISTS) {
      h.listTimer = setTimeout(() => peerList(h, 0), 20000);
      return;
    }
    const pj = new window.peerjs.Peer(NAME + 'list-' + k);
    pj.on('open', () => {
      if (h.closed || h.list) return destroy(pj);
      h.list = pj;
    });
    pj.on('connection', (c) => serve(h, c));
    pj.on('error', (e) => {
      if (h.closed || h.list === pj) return;
      destroy(pj);
      if (e.type === 'unavailable-id') peerList(h, k + 1);
      else h.listTimer = setTimeout(() => peerList(h, 0), 20000);
    });
  }

  // A PeerJS link to the host: a join screen watching its beacon, or a joiner with its offer.
  function serve(h, c) {
    c.on('data', (m) => {
      if (h.closed || !m || typeof m !== 'object') return;
      if (m.op === 'watch') {
        if (!h.watchers.includes(c)) h.watchers.push(c);
        if (h.beacon) c.send({ op: 'beacon', beacon: toB64(h.beacon) });
      } else if (m.op === 'join' && typeof m.sdp === 'string' && m.sdp.length < 20000) {
        accept(h, { id: c.peer, sdp: m.sdp }, (sdp) => {
          c.send({ op: 'answer', sdp });
          return Promise.resolve();
        });
      }
    });
    c.on('close', () => { h.watchers = h.watchers.filter((w) => w !== c); });
    c.on('error', () => { h.watchers = h.watchers.filter((w) => w !== c); });
  }

  function pushBeacon(h, force) {
    const now = Date.now();
    if (!h.beacon || (!force && now - h.pushed < PUSH_MS)) return;
    h.pushed = now;
    const b = toB64(h.beacon);
    h.watchers.forEach((c) => {
      try { if (c.open) c.send({ op: 'beacon', beacon: b }); } catch (e) { /* closing */ }
    });
  }

  function accept(h, offer, reply) {
    if (h.noRtc || h.seen.has(offer.id) || h.peers.length >= 8) return;
    h.seen.add(offer.id);
    const n = nextPeer++;
    const peer = { id: offer.id, addr: (0x0a4e0000 | (n & 0xffff)) >>> 0, port: 40000 + (n % 20000) };
    const forget = () => {
      h.peers = h.peers.filter((p) => p !== peer);
      closePc(peer.pc);
    };
    try {
      Object.assign(peer, link((data) => inbox.push({ addr: peer.addr, port: peer.port, data })));
    } catch (e) {
      say('cannot make a link for a joiner (' + e.message + ')');
      return;
    }
    h.peers.push(peer);
    watch(peer.pc, forget);
    peer.pc
      .setRemoteDescription({ type: 'offer', sdp: offer.sdp })
      .then(() => peer.pc.createAnswer())
      .then((a) => peer.pc.setLocalDescription(a))
      .then(() => gathered(peer.pc))
      .then(() => reply(peer.pc.localDescription.sdp))
      .then(() => say('answered a joiner'))
      .catch((e) => {
        say('could not answer a joiner (' + e.message + ')');
        forget();
      });
  }

  function hostClose() {
    const h = host;
    if (!h || h.closed) return;
    h.closed = true;
    clearTimeout(h.timer);
    clearTimeout(h.listTimer);
    if (h.code && !h.pj) call('close', { code: h.code, secret: h.secret }).catch(() => {});
    setTimeout(() => {
      h.peers.forEach((p) => closePc(p.pc));
      destroy(h.pj);
      destroy(h.list);
      if (host === h) host = null;
    }, LINGER_MS);
    say('room ' + (h.code || '(no code yet)') + ' closed');
  }

  // The host's tab closed (or another page opened in it): its room leaves the list now, not 30 s later. (Back from the browser's
  // page cache, the next call opens the room again under its code.)
  addEventListener('pagehide', () => {
    const h = host;
    if (!h || h.closed) return;
    if (h.pj) {
      destroy(h.list);
      return;
    }
    if (h.code && navigator.sendBeacon) navigator.sendBeacon(API, JSON.stringify({ op: 'close', code: h.code, secret: h.secret }));
  });

  // The room's code once it has one; -1 not yet, -2 the matchmaker cannot be reached, -3 no WebRTC (src/net/lobby.h).
  function hostState() {
    const h = host;
    if (!h || h.closed) return -1;
    if (h.noRtc) return -3;
    return h.code ? h.bits : h.failed ? -2 : -1;
  }

  // ---- joining: an offer to the room, the host's answer, the channel open (then the game's session starts over it)

  function joinStart(bits) {
    joinCancel();
    const j = (join = { code: codeText(bits), id: '', state: 0, reason: '', closed: false, timer: 0, deadline: 0, addr: 0, port: 0, pj: null });
    const fail = (why) => {
      if (j.closed || j.state !== 0) return;
      j.state = -1;
      j.reason = why;
      clearTimeout(j.timer);
      clearTimeout(j.deadline);
      if (j.pc) closePc(j.pc);
      destroy(j.pj);
      say('joining ' + j.code + ': ' + why);
    };
    const said = (r) => (r.error === 'no room' ? 'NO ROOM ' + j.code + ' IS OPEN' : 'THE ROOM SERVER SAYS: ' + String(r.error).toUpperCase());
    if (!hasRtc()) return fail('THIS BROWSER HAS NO WEBRTC: CO-OP NEEDS IT');
    try {
      Object.assign(j, link((data) => inbox.push({ addr: j.addr, port: j.port, data })));
    } catch (e) {
      return fail('THIS BROWSER COULD NOT START A LINK');
    }
    j.dc.onopen = () => {
      if (j.closed || j.state !== 0) return;
      j.state = 1;
      clearTimeout(j.timer);
      clearTimeout(j.deadline);
      const pj = j.pj;  // (the matchmaker's link did its work: the channel is the pages' own)
      setTimeout(() => destroy(pj), 1000);
      say('the link to room ' + j.code + ' is open');
    };
    watch(j.pc, () => fail('NO WAY THROUGH TO THE HOST FROM HERE: TRY ANOTHER WI-FI'));
    j.deadline = setTimeout(() => fail('THE HOST DID NOT ANSWER'), 30000);
    const offered = j.pc.createOffer().then((o) => j.pc.setLocalDescription(o)).then(() => gathered(j.pc));
    if (viaPeer()) {
      offered.then(() => {
        if (j.closed || j.state !== 0) return;
        const pj = (j.pj = new window.peerjs.Peer());
        pj.on('open', () => {
          if (j.closed || j.state !== 0) return;
          const c = pj.connect(NAME + 'room-' + j.code, { serialization: 'json', reliable: true });
          c.on('open', () => c.send({ op: 'join', sdp: j.pc.localDescription.sdp }));
          c.on('data', (m) => {
            if (j.closed || j.state !== 0 || !m || m.op !== 'answer' || typeof m.sdp !== 'string') return;
            j.pc.setRemoteDescription({ type: 'answer', sdp: m.sdp }).catch(() => fail('THE HOST ANSWERED IN A WAY THIS BROWSER CANNOT USE'));
          });
        });
        pj.on('error', (e) => {
          const why = peerSays(e);
          fail(why === 'gone' ? 'NO ROOM ' + j.code + ' IS OPEN' : why);
        });
      }, () => fail('THIS BROWSER COULD NOT START A LINK'));
      say('joining room ' + j.code);
      return;
    }
    const poll = () => {
      if (j.closed || j.state !== 0) return;
      call('poll', { code: j.code, id: j.id })
        .then((r) => {
          if (j.closed || j.state !== 0) return;
          if (r.error) return fail(r.error === 'no room' ? 'ROOM ' + j.code + ' HAS CLOSED' : said(r));
          if (r.sdp) return j.pc.setRemoteDescription({ type: 'answer', sdp: r.sdp }).catch(() => fail('THE HOST ANSWERED IN A WAY THIS BROWSER CANNOT USE'));
          j.timer = setTimeout(poll, 1000);
        })
        .catch(() => {
          if (!j.closed && j.state === 0) j.timer = setTimeout(poll, 2000);
        });
    };
    offered
      .then(() => call('join', { code: j.code, sdp: j.pc.localDescription.sdp }))
      .then(
        (r) => {
          if (j.closed || j.state !== 0) return;
          if (r.error) return fail(said(r));
          j.id = r.id;
          poll();
        },
        (e) => fail(e instanceof TypeError ? 'NO CONNECTION TO THE ROOM SERVER' : 'THIS BROWSER COULD NOT START A LINK'),
      );
    say('joining room ' + j.code);
  }

  function joinCancel() {
    const j = join;
    if (!j) return;
    join = null;
    j.closed = true;
    clearTimeout(j.timer);
    clearTimeout(j.deadline);
    if (j.pc) closePc(j.pc);
    destroy(j.pj);
  }

  // The session is over: an open channel closes once ENet's goodbye has gone, one still opening at once.
  function leave() {
    const j = join;
    if (!j) return;
    if (j.state !== 1) return joinCancel();
    j.closed = true;
    setTimeout(() => {
      closePc(j.pc);
      destroy(j.pj);
      if (join === j) join = null;
    }, LINGER_MS);
  }

  // ---- the join screen's list: the open rooms (the room server's, asked every 3 s; or the PeerJS list names, watched)

  function browse(on) {
    if (!on) {
      if (browser) {
        browser.closed = true;
        clearTimeout(browser.timer);
        destroy(browser.pj);
      }
      browser = null;
      return;
    }
    if (browser) return;
    const b = (browser = { rooms: [], closed: false, timer: 0, pj: null, slots: [] });
    if (viaPeer()) return peerBrowse(b);
    const tick = () => {
      call('rooms', {})
        .then((r) => {
          if (!b.closed && Array.isArray(r.rooms)) b.rooms = r.rooms.map(fromB64);
        })
        .catch(() => {})
        .then(() => {
          if (!b.closed) b.timer = setTimeout(tick, 3000);
        });
    };
    tick();
  }

  // Each list name held by a host is watched over a PeerJS link (its beacon comes every 2 s); a free one is asked again every 9 s.
  function peerBrowse(b) {
    const pj = (b.pj = new window.peerjs.Peer());
    for (let k = 0; k < LISTS; ++k) b.slots.push({ c: null, beacon: null, at: 0, next: 0 });
    const probe = (k) => {
      const s = b.slots[k];
      const c = (s.c = pj.connect(NAME + 'list-' + k, { serialization: 'json', reliable: true }));
      s.next = Date.now() + 9000;
      c.on('open', () => c.send({ op: 'watch' }));
      c.on('data', (m) => {
        if (s.c === c && m && m.op === 'beacon' && typeof m.beacon === 'string') s.beacon = fromB64(m.beacon), (s.at = Date.now());
      });
      const lost = () => {
        if (s.c === c) s.c = null, (s.beacon = null);
      };
      c.on('close', lost);
      c.on('error', lost);
    };
    pj.on('error', (e) => {
      const m = e && e.type === 'peer-unavailable' && /list-(\d+)/.exec(e.message || '');  // (a list name nobody holds)
      if (m && b.slots[+m[1]]) {
        const s = b.slots[+m[1]];
        try { if (s.c) s.c.close(); } catch (x) { /* closed */ }
        s.c = null;
        s.beacon = null;
      }
    });
    const tick = () => {
      if (b.closed) return;
      const now = Date.now();
      b.rooms = [];
      b.slots.forEach((s, k) => {
        if (s.beacon && now - s.at < STALE_MS) b.rooms.push(s.beacon);
        else if (s.c && s.at && now - s.at >= STALE_MS) {  // a host gone quiet (a phone asleep): drop it, ask again later
          try { s.c.close(); } catch (x) { /* closed */ }
          s.c = null;
          s.beacon = null;
        }
        if (!s.c && pj.open && !pj.destroyed && now >= s.next) probe(k);
      });
      b.timer = setTimeout(tick, 1000);
    };
    tick();
  }

  // ---- the datagrams (src/net/wire.cpp)

  function send(addr, port, data) {
    let dc = null;
    if (join && join.state === 1) {
      join.addr = addr;
      join.port = port;
      dc = join.dc;
    } else if (host) {
      const p = host.peers.find((q) => q.addr === addr && q.port === port);
      dc = p ? p.dc : null;
    }
    if (!dc || dc.readyState !== 'open' || dc.bufferedAmount > BUFFERED_MAX) return false;
    try {
      dc.send(data);
      return true;
    } catch (e) {
      return false;
    }
  }

  return {
    send,
    recv: () => inbox.shift(),
    pending: () => inbox.length,
    reset: () => { inbox.length = 0; },
    hostOpen,
    hostClose,
    hostState,
    beacon: (bytes) => {
      if (!host || host.closed) return;
      const changed = !host.beacon || host.beacon.length !== bytes.length || host.beacon.some((v, i) => v !== bytes[i]);
      host.beacon = bytes;
      if (host.pj) pushBeacon(host, changed);
    },
    joinStart,
    joinCancel,
    leave,
    joinState: () => (join ? join.state : -2),
    joinReason: () => (join ? join.reason : ''),
    browse,
    rooms: () => (browser ? browser.rooms : []),
  };
})();
