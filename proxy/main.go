// Local proxy: runs in each teammate's container. The Multica daemon, CLI and our worker
// talk to it on localhost; it adds the Cloudflare Access service token and forwards to
// the real hostname. WebSockets included (httputil.ReverseProxy forwards upgrades).
//
//	LISTEN=127.0.0.1:19700 UPSTREAM=https://multica.example.com \
//	CF_ACCESS_CLIENT_ID_FILE=... CF_ACCESS_CLIENT_SECRET_FILE=... ./proxy
package main

import (
	"errors"
	"log"
	"net"
	"net/http"
	"net/http/httputil"
	"net/url"
	"os"
	"strings"
)

func newProxy(up *url.URL, id, secret string) http.Handler {
	return &httputil.ReverseProxy{
		FlushInterval: -1,
		Rewrite: func(r *httputil.ProxyRequest) {
			r.SetURL(up) // also sets the outgoing Host to the upstream's
			r.Out.Header.Set("CF-Access-Client-Id", id)
			r.Out.Header.Set("CF-Access-Client-Secret", secret)
		},
	}
}

// Anyone who can reach the port gets through Access, so only loopback is allowed.
func checkListen(addr string) error {
	host, _, err := net.SplitHostPort(addr)
	if ip := net.ParseIP(host); err != nil || ip == nil || !ip.IsLoopback() {
		return errors.New("LISTEN must be a loopback IP and port")
	}
	return nil
}

// The service token must not cross the network in clear text.
func checkUpstream(raw string) (*url.URL, error) {
	up, err := url.Parse(raw)
	if err != nil || up.Scheme != "https" || up.Host == "" {
		return nil, errors.New("UPSTREAM must be a full https:// URL")
	}
	return up, nil
}

func secretFrom(name string) string {
	b, err := os.ReadFile(os.Getenv(name))
	if err != nil {
		log.Fatalf("%s: %v", name, err)
	}
	v := strings.TrimSpace(string(b))
	if v == "" {
		log.Fatalf("%s: file is empty", name)
	}
	return v
}

func main() {
	listen := os.Getenv("LISTEN")
	if err := checkListen(listen); err != nil {
		log.Fatal(err)
	}
	up, err := checkUpstream(os.Getenv("UPSTREAM"))
	if err != nil {
		log.Fatal(err)
	}
	h := newProxy(up, secretFrom("CF_ACCESS_CLIENT_ID_FILE"), secretFrom("CF_ACCESS_CLIENT_SECRET_FILE"))
	log.Printf("%s -> %s", listen, up.Host)
	log.Fatal(http.ListenAndServe(listen, h))
}
