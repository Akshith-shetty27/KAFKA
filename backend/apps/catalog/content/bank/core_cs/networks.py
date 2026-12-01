"""Computer networks: 40 more questions (layers, addressing, TCP/UDP, HTTP, security, infrastructure)."""

from . import concept, mcq

QUESTIONS = [
    # ---------------------------------------------------------------- multiple choice
    mcq(
        "cn-transport-layer-mcq", "End-to-end reliable delivery",
        "Which OSI layer is responsible for end-to-end delivery between processes, including reliability and ports?",
        ["Network", "Transport", "Session", "Data link"], "B",
        """
        The **transport layer** (TCP, UDP) carries data between *processes* on two hosts, identified by port
        numbers; TCP adds reliability and ordering. The network layer (IP) only moves packets between *hosts*.
        """,
    ),
    mcq(
        "cn-switch-layer-mcq", "Which layer does a switch work at?",
        "A traditional Ethernet switch operates at which layer?",
        ["Physical (layer 1)", "Data link (layer 2)", "Network (layer 3)", "Transport (layer 4)"], "B",
        """
        A **switch** forwards frames using **MAC addresses** (layer 2), learning which port each MAC lives on.
        A **hub** is layer 1 (repeats bits to all ports); a **router** is layer 3 (IP addresses).
        """,
    ),
    mcq(
        "cn-mac-length-mcq", "Size of a MAC address",
        "How long is a MAC address?",
        ["32 bits", "48 bits", "64 bits", "128 bits"], "B",
        """
        A MAC address is **48 bits**, written as six hex pairs (`3C:22:FB:9A:10:7E`). The first 24 bits
        identify the manufacturer (OUI). IPv4 is 32 bits and IPv6 is 128 bits.
        """,
    ),
    mcq(
        "cn-ipv6-length-mcq", "Size of an IPv6 address",
        "How many bits are in an IPv6 address?",
        ["32", "48", "64", "128"], "D",
        """
        IPv6 uses **128-bit** addresses (eight groups of four hex digits), about 3.4 × 10³⁸ addresses — the
        main reason it exists is that 32-bit IPv4 ran out.
        """,
    ),
    mcq(
        "cn-private-ip-mcq", "Which address is private?",
        "Which of these is a private IPv4 address?",
        ["8.8.8.8", "192.168.1.10", "172.32.0.1", "11.0.0.1"], "B",
        """
        Private ranges (RFC 1918): **10.0.0.0/8**, **172.16.0.0 – 172.31.255.255** and **192.168.0.0/16**.
        `172.32.0.1` is just outside the 172 range, and `8.8.8.8` is Google's public DNS.
        """,
    ),
    mcq(
        "cn-cidr-hosts-mcq", "Usable hosts in a /28",
        "How many usable host addresses does a /28 IPv4 subnet have?",
        ["16", "14", "30", "12"], "B",
        """
        /28 leaves 32 − 28 = 4 host bits → 2⁴ = 16 addresses. Subtract the **network** and **broadcast**
        addresses: **14** usable hosts. (General rule: 2ʰ − 2 for h host bits.)
        """,
    ),
    mcq(
        "cn-subnet-mask-mcq", "Mask for /27",
        "What is the dotted-decimal subnet mask for a /27 network?",
        ["255.255.255.192", "255.255.255.224", "255.255.255.240", "255.255.255.248"], "B",
        """
        /27 = 24 ones + 3 more ones in the last octet: `11100000` = 128 + 64 + 32 = **224**.
        (/26 → .192, /28 → .240, /29 → .248.)
        """,
        "medium",
    ),
    mcq(
        "cn-dns-port-mcq", "DNS port",
        "Which port and protocol does a normal DNS query use?",
        ["TCP 80", "UDP 53", "UDP 67", "TCP 25"], "B",
        """
        DNS queries go to **port 53**, normally over **UDP** (small, fast, one request/response). TCP 53 is
        used for large responses and zone transfers. 67 is DHCP, 25 is SMTP, 80 is HTTP.
        """,
    ),
    mcq(
        "cn-ssh-port-mcq", "SSH port",
        "Which port does SSH use by default?",
        ["21", "22", "23", "443"], "B",
        """
        **SSH: 22.** FTP uses 21, Telnet 23 (unencrypted — SSH replaced it), HTTPS 443.
        """,
    ),
    mcq(
        "cn-dhcp-mcq", "What DHCP does",
        "What is DHCP used for?",
        [
            "Translating domain names to IP addresses",
            "Automatically giving a device an IP address, subnet mask, gateway and DNS server",
            "Encrypting web traffic",
            "Finding a MAC address from an IP address",
        ], "B",
        """
        When you join Wi-Fi, **DHCP** hands out the network settings in four steps — **DORA**: Discover,
        Offer, Request, Acknowledge. Name → IP is DNS; IP → MAC is ARP.
        """,
    ),
    mcq(
        "cn-ping-mcq", "Which protocol does ping use?",
        "The `ping` command is built on which protocol?",
        ["TCP", "UDP", "ICMP", "ARP"], "C",
        """
        `ping` sends **ICMP** Echo Request messages and waits for Echo Replies, measuring round-trip time.
        `traceroute` also relies on ICMP (Time Exceeded messages).
        """,
    ),
    mcq(
        "cn-flow-control-mcq", "TCP flow control",
        "How does TCP stop a fast sender from overwhelming a slow receiver?",
        [
            "Slow start",
            "The receiver advertises a window size (sliding window)",
            "Checksums",
            "The three-way handshake",
        ], "B",
        """
        That's **flow control**: the receiver tells the sender how much buffer space it has (the *receive
        window*), and the sender never has more unacknowledged bytes than that. Slow start is part of
        **congestion** control, which protects the network, not the receiver.
        """,
    ),
    mcq(
        "cn-slow-start-mcq", "TCP slow start",
        "During TCP slow start, the congestion window…",
        [
            "Stays fixed at one segment",
            "Roughly doubles every round-trip time until it reaches the threshold",
            "Grows by one segment per round trip",
            "Shrinks to zero",
        ], "B",
        """
        Slow start begins small and grows **exponentially** (each ACK adds a segment, so the window doubles
        per RTT). At `ssthresh` it switches to **congestion avoidance** — linear growth of about one segment
        per RTT. On loss, the window is cut.
        """,
        "medium",
    ),
    mcq(
        "cn-udp-use-mcq", "Best fit for UDP",
        "Which application is the best fit for UDP?",
        ["Downloading a file", "Sending an email", "A live video call", "Loading a bank's web page"], "C",
        """
        A **live call** prefers fresh data over perfect data: a late retransmitted packet is useless, so
        UDP's low delay wins. Downloads, email and web pages need every byte, so they use TCP (or QUIC,
        which builds reliability on top of UDP).
        """,
    ),
    mcq(
        "cn-cookie-mcq", "Remembering a logged-in user",
        "HTTP is stateless. How does a website usually remember that you're logged in across requests?",
        [
            "It keeps the TCP connection open forever",
            "The server sets a cookie (e.g. a session ID) that the browser sends with each request",
            "It stores your password in the URL",
            "By your IP address",
        ], "B",
        """
        After login the server sends `Set-Cookie: sessionid=…`; the browser attaches it to later requests,
        and the server looks up the session. (Token-based APIs send a token in the `Authorization` header
        instead.) IP addresses change and are shared, so they can't identify a user.
        """,
    ),
    mcq(
        "cn-403-mcq", "Logged in, but not allowed",
        "A logged-in user requests a page they have no permission to see. Which status code fits?",
        ["400 Bad Request", "401 Unauthorized", "403 Forbidden", "404 Not Found"], "C",
        """
        **403 Forbidden** — the server knows who you are and still refuses. **401** means you aren't
        authenticated (no or invalid credentials). 400 is a malformed request; 404 means it doesn't exist.
        """,
    ),
    mcq(
        "cn-idempotent-mcq", "Not idempotent",
        "Which HTTP method is **not** idempotent?",
        ["GET", "PUT", "DELETE", "POST"], "D",
        """
        Idempotent = sending it twice has the same effect as once. `GET`, `PUT` (set to this value) and
        `DELETE` are idempotent. **POST** usually creates something, so two POSTs can create two orders —
        that's why payment pages warn you not to resubmit.
        """,
    ),
    mcq(
        "cn-nat-mcq", "What NAT does",
        "What does NAT (Network Address Translation) on a home router do?",
        [
            "Converts domain names to IP addresses",
            "Lets many devices with private IPs share one public IP address",
            "Encrypts all traffic",
            "Assigns MAC addresses",
        ], "B",
        """
        The router rewrites each outgoing packet's private source IP and port to its single **public IP** and
        a port, remembering the mapping to send replies back. It saved IPv4 from running out sooner, but makes
        incoming connections harder (hence port forwarding).
        """,
    ),
    mcq(
        "cn-tls-symmetric-mcq", "Why TLS uses symmetric encryption for data",
        "After the TLS handshake, the actual data is encrypted with a symmetric key. Why?",
        [
            "Symmetric encryption is much faster for bulk data",
            "Asymmetric encryption isn't secure",
            "Symmetric keys never need to be exchanged",
            "Browsers don't support asymmetric encryption",
        ], "A",
        """
        Public-key (asymmetric) crypto is slow, so TLS uses it only during the **handshake** to authenticate
        the server (certificate) and agree on a shared secret (e.g. ECDHE). Then fast **symmetric** ciphers
        like AES encrypt the actual data.
        """,
        "medium",
    ),
    mcq(
        "cn-hub-mcq", "What a hub does with a frame",
        "When a hub receives a frame on one port, it…",
        [
            "Sends it only to the destination port",
            "Repeats it out of every other port",
            "Drops it if the MAC is unknown",
            "Routes it using the IP address",
        ], "B",
        """
        A **hub** is a dumb layer-1 repeater: everything goes everywhere, so all ports share one collision
        domain. A **switch** learns MAC addresses and sends the frame only to the right port.
        """,
    ),
    mcq(
        "cn-star-topology-mcq", "Single point of failure",
        "In which topology does the whole network go down if the central device fails?",
        ["Mesh", "Star", "Ring with a backup path", "Fully connected"], "B",
        """
        In a **star**, every device connects to a central switch or hub — easy to manage, and one broken cable
        affects only one device, but the centre is a **single point of failure**. A mesh has redundant paths.
        """,
    ),
    mcq(
        "cn-sequence-number-mcq", "In-order delivery in TCP",
        "Which TCP header field lets the receiver put segments back in the right order?",
        ["Port number", "Sequence number", "Window size", "Checksum"], "B",
        """
        Each byte has a **sequence number**; the receiver reorders segments and spots gaps, and its
        **acknowledgement number** tells the sender what it has received. The checksum detects corruption.
        """,
    ),
    mcq(
        "cn-tcp-teardown-mcq", "Closing a TCP connection",
        "How many segments are exchanged in a normal TCP connection termination?",
        ["2", "3", "4", "5"], "C",
        """
        Each side closes its direction separately: **FIN → ACK, FIN → ACK** = 4 segments (the middle ACK and
        FIN are sometimes combined into 3). Opening uses the three-way handshake: SYN, SYN-ACK, ACK.
        """,
    ),
    mcq(
        "cn-websocket-mcq", "Persistent two-way connection",
        "Which protocol gives a browser a persistent, full-duplex connection to a server for real-time apps like chat?",
        ["FTP", "WebSocket", "SMTP", "DHCP"], "B",
        """
        **WebSocket** starts as an HTTP request with `Upgrade: websocket`, then keeps one TCP connection open so
        either side can send messages at any time — no polling.
        """,
    ),
    mcq(
        "cn-smtp-mcq", "Sending email",
        "Which protocol is used to **send** email between mail servers?",
        ["IMAP", "POP3", "SMTP", "HTTP"], "C",
        """
        **SMTP** sends (client → server and server → server). **IMAP** and **POP3** are for reading mail from
        your mailbox (IMAP keeps it on the server and syncs; POP3 usually downloads it).
        """,
    ),
    # ---------------------------------------------------------------- explain in your own words
    concept(
        "cn-tcp-ip-model", "The TCP/IP model",
        "Describe the four layers of the TCP/IP model and how they map to OSI.",
        """
        | TCP/IP layer | OSI layers | Examples |
        |---|---|---|
        | Application | Application, Presentation, Session | HTTP, DNS, SMTP, SSH |
        | Transport | Transport | TCP, UDP |
        | Internet | Network | IP, ICMP |
        | Link (network access) | Data link, Physical | Ethernet, Wi-Fi, ARP |

        Data is **encapsulated** on the way down: application data → TCP segment → IP packet → Ethernet frame,
        and unwrapped on the way up. OSI is the teaching model; TCP/IP is what the internet actually runs.
        """,
    ),
    concept(
        "cn-ip-vs-mac", "IP address vs MAC address",
        "What is the difference between an IP address and a MAC address? Why do we need both?",
        """
        - **MAC address** — 48-bit hardware address of a network card; used for delivery *within one local
          network* (layer 2). Like a person's name.
        - **IP address** — logical address assigned by the network; used to route *across networks* (layer 3).
          Like a postal address — it changes when you move.

        A packet keeps the same source/destination IP end to end, but at each hop the MAC addresses change
        (next hop's MAC, found with **ARP**).
        """,
    ),
    concept(
        "cn-ipv4-vs-ipv6", "IPv4 vs IPv6",
        "Compare IPv4 and IPv6.",
        """
        | | IPv4 | IPv6 |
        |---|---|---|
        | Address size | 32 bits (~4.3 billion) | 128 bits (practically unlimited) |
        | Written as | `192.168.1.1` | `2001:db8::1` |
        | Configuration | Manual or DHCP | SLAAC (auto) or DHCPv6 |
        | NAT | Widely needed | Not needed |
        | Header | Variable, has checksum | Fixed 40 bytes, simpler, no checksum |
        | Broadcast | Yes | No — uses multicast |

        IPv6 exists mainly because IPv4 addresses ran out; both run side by side today (dual stack).
        """,
    ),
    concept(
        "cn-subnetting", "Subnetting",
        "What is subnetting, and why do networks use it?",
        """
        **Subnetting** splits one IP network into smaller networks by borrowing host bits for the network
        part. Example: `192.168.1.0/24` (254 hosts) → four `/26` subnets of 62 hosts each.

        Why:

        - **Smaller broadcast domains** — less broadcast traffic.
        - **Security and organisation** — separate departments or servers; firewall between subnets.
        - **Efficient use of addresses** — give each network roughly the size it needs.

        A device uses its **subnet mask** to decide: is the destination in my subnet (deliver directly) or
        not (send to the gateway)?
        """,
    ),
    concept(
        "cn-tcp-reliability", "How TCP makes delivery reliable",
        "IP can lose, duplicate or reorder packets. How does TCP give a reliable byte stream on top of it?",
        """
        - **Sequence numbers** — every byte is numbered, so the receiver can reorder and detect duplicates.
        - **Acknowledgements** — the receiver confirms what it has received.
        - **Retransmission** — unacknowledged data is resent after a timeout or three duplicate ACKs (fast retransmit).
        - **Checksums** — corrupted segments are discarded (and then retransmitted).
        - **Flow control** — the receive window prevents overflowing the receiver.
        - **Congestion control** — slow start / congestion avoidance prevents overloading the network.
        - **Connection setup and teardown** — the three-way handshake syncs sequence numbers.
        """,
    ),
    concept(
        "cn-flow-vs-congestion", "Flow control vs congestion control",
        "What is the difference between flow control and congestion control in TCP?",
        """
        - **Flow control** protects the **receiver**: it advertises its free buffer space (receive window),
          and the sender stays within it. End to end, between two hosts.
        - **Congestion control** protects the **network**: the sender keeps a congestion window it adjusts
          from signs of congestion (lost packets, delays) — slow start, congestion avoidance, fast recovery.

        The sender may have at most `min(receive window, congestion window)` bytes unacknowledged.
        """,
        "medium",
    ),
    concept(
        "cn-http-versions", "HTTP/1.1 vs HTTP/2 vs HTTP/3",
        "How did HTTP change from 1.1 to 2 to 3?",
        """
        - **HTTP/1.1** — text protocol; keep-alive connections, but one request at a time per connection,
          so browsers open ~6 connections and slow responses block those behind them (head-of-line blocking).
        - **HTTP/2** — binary framing and **multiplexing**: many requests in parallel over one TCP connection,
          plus header compression (HPACK). But a lost TCP packet still stalls every stream.
        - **HTTP/3** — runs over **QUIC** (on UDP): streams are independent at the transport level, TLS 1.3 is
          built in, and connections set up faster and survive network changes (Wi-Fi → mobile).
        """,
        "medium",
    ),
    concept(
        "cn-cookies-sessions-tokens", "Cookies, sessions and tokens",
        "Explain cookies, server sessions and token-based authentication (like JWT).",
        """
        - **Cookie** — a small piece of data the server asks the browser to store and send back with every
          request to that site. Flags like `HttpOnly`, `Secure`, `SameSite` make it safer.
        - **Session** — state kept **on the server** (who is logged in, cart). The cookie only carries a
          random session ID. Easy to revoke; the server must store sessions.
        - **Token (e.g. JWT)** — a **signed** token holding the user's identity, sent in the `Authorization`
          header. The server verifies the signature without a lookup, so it scales across servers, but a
          token is hard to revoke before it expires, so keep expiry short.
        """,
    ),
    concept(
        "cn-get-vs-post", "GET vs POST",
        "What is the difference between GET and POST requests?",
        """
        | | GET | POST |
        |---|---|---|
        | Purpose | Read a resource | Send data to create or process something |
        | Data | In the URL query string | In the request body |
        | Idempotent / safe | Yes / yes | No / no |
        | Cached, bookmarked | Yes | No |
        | Size | Limited by URL length | Large bodies, files |

        Never put passwords or personal data in a GET URL — it ends up in browser history and server logs.
        """,
    ),
    concept(
        "cn-rest-api", "What makes an API RESTful?",
        "What is a REST API? Describe its main principles.",
        """
        **REST** is a style for web APIs built around **resources** identified by URLs and manipulated with
        standard HTTP methods:

        - `GET /orders/42` read, `POST /orders` create, `PUT/PATCH /orders/42` update, `DELETE /orders/42` delete.
        - **Stateless** — each request carries everything needed (e.g. its auth token); no server-side conversation state.
        - **Representations** — usually JSON.
        - **Status codes** carry meaning: 200, 201 Created, 400, 401, 404, 500.
        - Responses can be **cacheable**; the interface is **uniform** and the client and server are independent.
        """,
    ),
    concept(
        "cn-load-balancer", "Load balancers",
        "What does a load balancer do, and how does it choose a server?",
        """
        A **load balancer** sits in front of several servers and spreads incoming requests among them, so no
        server is overloaded and a failed one can be taken out (via **health checks**).

        Common algorithms: **round robin**, **least connections**, **weighted** (bigger servers get more),
        **IP hash** (same client → same server, for sticky sessions).

        **Layer 4** balancers route by IP and port (fast); **layer 7** balancers read HTTP (route `/api` and
        `/images` differently, terminate TLS).
        """,
    ),
    concept(
        "cn-proxy-vs-reverse-proxy", "Forward proxy vs reverse proxy",
        "What is the difference between a forward proxy and a reverse proxy?",
        """
        - **Forward proxy** — sits in front of **clients**. The client sends requests through it to the internet;
          websites see the proxy, not the client. Uses: company content filtering, caching, hiding client IPs.
        - **Reverse proxy** — sits in front of **servers**. Clients think they're talking to the server; the proxy
          forwards to the real backends. Uses: load balancing, TLS termination, caching, compression, shielding
          servers (Nginx, Cloudflare).

        Short version: a forward proxy acts for the client, a reverse proxy acts for the server.
        """,
    ),
    concept(
        "cn-cdn", "Content delivery networks",
        "What is a CDN and why does it make websites faster?",
        """
        A **CDN** is a network of servers around the world (edge servers) that keep cached copies of a site's
        static content — images, scripts, video.

        - A user is served from the **nearest** edge, so latency drops.
        - The **origin server** gets far less traffic.
        - It absorbs traffic spikes and DDoS attacks.

        DNS or anycast routing sends each user to a nearby edge. Freshness is controlled with cache headers
        (`Cache-Control`, TTL) and purges.
        """,
    ),
    concept(
        "cn-firewall", "Firewalls",
        "What does a firewall do? Compare packet-filtering and stateful firewalls.",
        """
        A **firewall** allows or blocks traffic between networks based on rules, e.g. "allow incoming TCP 443,
        block everything else".

        - **Packet filtering** (stateless) — checks each packet's IPs, ports and protocol on its own. Fast but simple.
        - **Stateful** — tracks connections, so replies to connections you started are allowed automatically and
          unsolicited packets are dropped.
        - **Application-layer / WAF** — inspects content (e.g. blocks SQL injection in HTTP requests).
        """,
    ),
    concept(
        "cn-symmetric-vs-asymmetric", "Symmetric vs asymmetric encryption",
        "Compare symmetric and asymmetric encryption and say how HTTPS uses both.",
        """
        - **Symmetric** — one shared key encrypts and decrypts (AES). Fast, but both sides must somehow share
          the key secretly first.
        - **Asymmetric** — a key pair: what the **public** key encrypts only the **private** key can decrypt
          (RSA, ECC). Slow, but solves key distribution and enables **digital signatures**.

        **HTTPS** combines them: during the TLS handshake the server proves its identity with its certificate
        (asymmetric), both sides agree on a session key (key exchange), then all data is encrypted with that
        symmetric key.
        """,
    ),
]
