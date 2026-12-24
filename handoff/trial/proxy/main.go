// Local proxy: runs in each teammate's container. The Multica daemon, CLI and our worker
// talk to it on localhost; it adds the Cloudflare Access service token and forwards to
// the real hostname. Handles WebSockets (httputil.ReverseProxy forwards upgrades).
//
//	LISTEN=127.0.0.1:19700 UPSTREAM=https://multica.example.com \
//	CF_ACCESS_CLIENT_ID_FILE=/run/secrets/cf-id CF_ACCESS_CLIENT_SECRET_FILE=/run/secrets/cf-secret ./proxy
package main

import (
	"log"
	"net"
	"net/http"
	"net/http/httputil"
	"net/url"
	"os"
	"strings"
)

func secret(name string) string {
	b, err := os.ReadFile(os.Getenv(name))
	if err != nil {
		log.Fatalf("%s: %v", name, err)
	}
	return strings.TrimSpace(string(b))
}

func main() {
	up, err := url.Parse(os.Getenv("UPSTREAM"))
	if err != nil || up.Host == "" {
		log.Fatal("UPSTREAM must be a full URL")
	}
	host, _, err := net.SplitHostPort(os.Getenv("LISTEN"))
	if ip := net.ParseIP(host); err != nil || ip == nil || !ip.IsLoopback() {
		log.Fatal("LISTEN must be a loopback IP and port: anyone who can reach this port gets through Access")
	}
	id, sec := secret("CF_ACCESS_CLIENT_ID_FILE"), secret("CF_ACCESS_CLIENT_SECRET_FILE")
	rp := &httputil.ReverseProxy{
		FlushInterval: -1,
		Rewrite: func(r *httputil.ProxyRequest) {
			r.SetURL(up) // also sets the outgoing Host to the upstream's
			r.Out.Header.Set("CF-Access-Client-Id", id)
			r.Out.Header.Set("CF-Access-Client-Secret", sec)
		},
	}
	log.Printf("%s -> %s", os.Getenv("LISTEN"), up.Host)
	log.Fatal(http.ListenAndServe(os.Getenv("LISTEN"), rp))
}
