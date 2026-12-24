package main

import (
	"bufio"
	"fmt"
	"io"
	"net"
	"net/http"
	"net/http/httptest"
	"net/url"
	"strings"
	"testing"
	"time"
)

// upstream answers 403 without the service token, like Access, and echoes one line on /ws.
func upstream(t *testing.T) *url.URL {
	s := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Header.Get("CF-Access-Client-Id") != "id" || r.Header.Get("CF-Access-Client-Secret") != "sec" {
			http.Error(w, "Forbidden", 403)
			return
		}
		if r.URL.Path != "/ws" {
			fmt.Fprintf(w, "%s %s %s", r.Host, r.Header.Get("Authorization"), r.URL.RequestURI())
			return
		}
		c, rw, err := w.(http.Hijacker).Hijack()
		if err != nil {
			t.Error(err)
			return
		}
		defer c.Close()
		io.WriteString(c, "HTTP/1.1 101 Switching Protocols\r\nConnection: Upgrade\r\nUpgrade: websocket\r\n\r\n")
		l, _ := rw.ReadString('\n')
		io.WriteString(c, "echo "+l)
	}))
	t.Cleanup(s.Close)
	u, _ := url.Parse(s.URL)
	return u
}

func TestHeadersAndHost(t *testing.T) {
	up := upstream(t)
	p := httptest.NewServer(newProxy(up, "id", "sec"))
	defer p.Close()
	req, _ := http.NewRequest("GET", p.URL+"/api/x?a=1", nil)
	req.Header.Set("Authorization", "Bearer mul_t")
	req.Header.Set("CF-Access-Client-Id", "spoofed") // the caller cannot override the token
	res, err := http.DefaultClient.Do(req)
	if err != nil {
		t.Fatal(err)
	}
	b, _ := io.ReadAll(res.Body)
	if want := up.Host + " Bearer mul_t /api/x?a=1"; res.StatusCode != 200 || string(b) != want {
		t.Fatalf("got %d %q, want %q", res.StatusCode, b, want)
	}
}

func TestWebSocketUpgrade(t *testing.T) {
	p := httptest.NewServer(newProxy(upstream(t), "id", "sec"))
	defer p.Close()
	c, err := net.Dial("tcp", strings.TrimPrefix(p.URL, "http://"))
	if err != nil {
		t.Fatal(err)
	}
	defer c.Close()
	c.SetDeadline(time.Now().Add(5 * time.Second))
	io.WriteString(c, "GET /ws HTTP/1.1\r\nHost: x\r\nConnection: Upgrade\r\nUpgrade: websocket\r\n\r\n")
	r := bufio.NewReader(c)
	res, err := http.ReadResponse(r, nil)
	if err != nil || res.StatusCode != 101 {
		t.Fatal(res, err)
	}
	io.WriteString(c, "hi\n")
	if l, err := r.ReadString('\n'); l != "echo hi\n" {
		t.Fatal(l, err)
	}
}

func TestRefusesUnsafeAddresses(t *testing.T) {
	for a, ok := range map[string]bool{"127.0.0.1:1": true, "[::1]:1": true, "0.0.0.0:1": false, ":1": false, "192.168.1.5:1": false, "localhost:1": false} {
		if (checkListen(a) == nil) != ok {
			t.Errorf("listen %q: want ok=%v", a, ok)
		}
	}
	for u, ok := range map[string]bool{"https://a.example": true, "http://a.example": false, "a.example": false, "": false} {
		if _, err := checkUpstream(u); (err == nil) != ok {
			t.Errorf("upstream %q: want ok=%v", u, ok)
		}
	}
}
