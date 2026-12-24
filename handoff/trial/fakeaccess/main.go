// TEST ONLY. Imitates Cloudflare Access with a Service Auth policy in front of Multica:
// 403 unless the two headers match a line "id secret" in TOKENS (re-read on every request).
package main

import (
	"log"
	"net/http"
	"net/http/httputil"
	"net/url"
	"os"
	"strings"
)

func main() {
	up, _ := url.Parse(os.Getenv("UPSTREAM"))
	rp := httputil.NewSingleHostReverseProxy(up)
	log.Fatal(http.ListenAndServe(os.Getenv("LISTEN"), http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		id, sec := r.Header.Get("CF-Access-Client-Id"), r.Header.Get("CF-Access-Client-Secret")
		b, _ := os.ReadFile(os.Getenv("TOKENS"))
		ok := false
		for _, l := range strings.Split(string(b), "\n") {
			ok = ok || (id != "" && l == id+" "+sec)
		}
		log.Printf("ok=%v ws=%v id=%s %s %s", ok, strings.EqualFold(r.Header.Get("Upgrade"), "websocket"), id, r.Method, r.URL.Path)
		if !ok {
			http.Error(w, "Forbidden", 403)
			return
		}
		r.Header.Del("CF-Access-Client-Id")
		r.Header.Del("CF-Access-Client-Secret")
		rp.ServeHTTP(w, r)
	})))
}
