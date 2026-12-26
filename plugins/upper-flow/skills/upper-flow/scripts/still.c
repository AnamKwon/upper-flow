/* still.c - small path tracer for making real pictures (product, still life, food, material close-ups) when there is
   no photo, image generator or Blender. Describe the scene in a separate file and compile it in:
     cc -O3 -ffast-math -pthread -DSCENE='"scene.h"' still.c -o still -lm
     ./still out.png 480 300 24        (width height samples; preview small, then 1400 900 120, about two minutes)
   scene.h defines, using the shapes below (y is up, any unit, floor usually at y=0):
     float map(V p, int *m)            signed distance, sets material index
     Mat material(int m, V p, V n)     colour may depend on position: stripes, glaze edge, speckle
     void setup(void)                  sets cam, target, fov (degrees), lens (blur radius), light position/size/power, sky
   See scene_example.h. Convert with: cwebp, sips -s format jpeg, or ffmpeg. */
#include <math.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
typedef struct { float x, y, z; } V;
typedef struct { V color; float rough, metal, coat, glow; } Mat;   /* coat: 0..1 clear glaze or lacquer over the colour */
static inline V v(float x, float y, float z) { return (V){x, y, z}; }
static inline V add(V a, V b) { return v(a.x+b.x, a.y+b.y, a.z+b.z); }
static inline V sub(V a, V b) { return v(a.x-b.x, a.y-b.y, a.z-b.z); }
static inline V mul(V a, float s) { return v(a.x*s, a.y*s, a.z*s); }
static inline V had(V a, V b) { return v(a.x*b.x, a.y*b.y, a.z*b.z); }
static inline float dot(V a, V b) { return a.x*b.x + a.y*b.y + a.z*b.z; }
static inline V cross(V a, V b) { return v(a.y*b.z-a.z*b.y, a.z*b.x-a.x*b.z, a.x*b.y-a.y*b.x); }
static inline float len(V a) { return sqrtf(dot(a, a)); }
static inline V norm(V a) { return mul(a, 1/(len(a)+1e-12f)); }
static inline float cl(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static inline float step01(float a, float b, float x) { x = cl((x-a)/(b-a), 0, 1); return x*x*(3-2*x); }
static inline V mix(V a, V b, float t) { return add(mul(a, 1-t), mul(b, t)); }
static inline V hex(unsigned c) { float r = (c>>16&255)/255.f, g = (c>>8&255)/255.f, b = (c&255)/255.f; return v(powf(r, 2.2f), powf(g, 2.2f), powf(b, 2.2f)); }
static float hash3(int x, int y, int z) { unsigned n = x*374761393u + y*668265263u + z*1274126177u; n = (n^(n>>13))*1274126177u; n ^= n>>16; return (n & 0xffffff)/16777215.f; }
static float noise(V p) {            /* 0..1 */
  int i = floorf(p.x), j = floorf(p.y), k = floorf(p.z); float a = p.x-i, b = p.y-j, c = p.z-k, r = 0;
  a = a*a*(3-2*a); b = b*b*(3-2*b); c = c*c*(3-2*c);
  for (int q = 0; q < 8; q++) { int X = q&1, Y = q>>1&1, Z = q>>2; r += hash3(i+X, j+Y, k+Z)*(X?a:1-a)*(Y?b:1-b)*(Z?c:1-c); }
  return r; }
static float fbm(V p) { return .5f*noise(p) + .3f*noise(mul(p, 2.1f)) + .2f*noise(mul(p, 4.3f)); }
/* shapes: distance from p to the shape at the origin; move with sub(p, centre) */
static inline float sphere(V p, float r) { return len(p) - r; }
static inline float rbox(V p, V half, float r) { V q = v(fabsf(p.x)-half.x+r, fabsf(p.y)-half.y+r, fabsf(p.z)-half.z+r); return len(v(fmaxf(q.x,0), fmaxf(q.y,0), fmaxf(q.z,0))) + fminf(fmaxf(q.x, fmaxf(q.y, q.z)), 0) - r; }
static inline float cyl(V p, float r, float h, float e) { float a = hypotf(p.x, p.z)-r+e, b = fabsf(p.y)-h+e; return fminf(fmaxf(a, b), 0) + hypotf(fmaxf(a, 0), fmaxf(b, 0)) - e; }
static inline float torus(V p, float R, float r) { return hypotf(hypotf(p.x, p.z)-R, p.y) - r; }
static inline float capsule(V p, V a, V b, float r) { V pa = sub(p, a), ba = sub(b, a); float h = cl(dot(pa, ba)/dot(ba, ba), 0, 1); return len(sub(pa, mul(ba, h))) - r; }
static inline float leaf(V p, float l, float w, float t) { float k = 1 - (p.x/l)*(p.x/l); return .5f*rbox(v(p.x, p.y - .12f*p.x*p.x/l, p.z), v(l, t, w*fmaxf(k, .05f)), t*.9f); }
/* thin wall following a profile of n (radius, y) points turned around the y axis: vases, bowls, cups, bottles, lamps */
static inline float turned(V p, const float (*f)[2], int n, float wall) { float r = hypotf(p.x, p.z), d = 1e9f;
  for (int i = 0; i+1 < n; i++) { float ax = f[i][0], ay = f[i][1], bx = f[i+1][0]-ax, by = f[i+1][1]-ay, h = cl(((r-ax)*bx+(p.y-ay)*by)/(bx*bx+by*by), 0, 1); d = fminf(d, hypotf(r-ax-bx*h, p.y-ay-by*h)); }
  return d - wall; }
/* rounder profile: writes 8 points per segment into out and returns the count */
static int smooth_profile(const float (*f)[2], int n, float (*out)[2]) { int c = 0; for (int i = 0; i+1 < n; i++) for (int s = 0; s < 8; s++) { float t = s/8.f; const float *a = f[i?i-1:0], *b = f[i], *d = f[i+1], *e = f[i+2<n?i+2:n-1];
  for (int k = 0; k < 2; k++) out[c][k] = .5f*(2*b[k] + (d[k]-a[k])*t + (2*a[k]-5*b[k]+4*d[k]-e[k])*t*t + (3*b[k]-a[k]-3*d[k]+e[k])*t*t*t); c++; } out[c][0] = f[n-1][0]; out[c][1] = f[n-1][1]; return c+1; }
static inline float join(float a, float b, float k) { float h = fmaxf(k-fabsf(a-b), 0)/k; return fminf(a, b) - h*h*k*.25f; }   /* soft union */
static inline V turn(V p, float deg) { float a = deg*.0174533f, c = cosf(a), s = sinf(a); return v(c*p.x+s*p.z, p.y, c*p.z-s*p.x); }  /* about y */
#define PUT(dist, id) do { float d_ = (dist); if (d_ < best) { best = d_; *m = (id); } } while (0)
/* same, but skips the shape while the ray is far from its bounding sphere: use it for every detailed object, 5-20x faster */
#define PUTIN(centre, radius, dist, id) do { float b_ = len(sub(p, centre)) - (radius); if (b_ > .15f*(radius)) { if (b_ < best) { best = b_; *m = (id); } } else PUT(dist, id); } while (0)
static V cam, target, light, light_color, sky_top, sky_low; static float fov = 30, lens = 0, light_size = 1, focus = 0, exposure = 1;
#include SCENE
static int W, H, N; static float *img; static int row; static pthread_mutex_t mu = PTHREAD_MUTEX_INITIALIZER;
static inline float rnd(unsigned *s) { *s = *s*1664525u + 1013904223u; unsigned x = *s; x = ((x>>((x>>28)+4))^x)*277803737u; x = (x>>22)^x; return (x>>8)/16777216.f; }
static V normal(V p, float e) { int m; V r = {0,0,0}; const V k[4] = {{1,-1,-1},{-1,-1,1},{-1,1,-1},{1,1,1}}; for (int i = 0; i < 4; i++) r = add(r, mul(k[i], map(add(p, mul(k[i], e)), &m))); return norm(r); }
static float march(V o, V d, float far, int *m) { float t = 0; for (int i = 0; i < 220 && t < far; i++) { float h = map(add(o, mul(d, t)), m); if (h < 2e-4f*(1+t)) return t; t += h*.9f; } return -1; }
static V around(V n, float cos_t, float phi) { V a = fabsf(n.x) > .6f ? v(0,1,0) : v(1,0,0), t = norm(cross(n, a)), b = cross(n, t); float s = sqrtf(fmaxf(0, 1-cos_t*cos_t)); return norm(add(add(mul(t, s*cosf(phi)), mul(b, s*sinf(phi))), mul(n, cos_t))); }
static V sky(V d) { return mix(sky_low, sky_top, step01(-.1f, .9f, d.y)); }
static V trace(V o, V d, unsigned *s) { V sum = {0,0,0}, w = {1,1,1};
  for (int b = 0; b < 5; b++) { int m = 0; float t = march(o, d, 200, &m);
    V L = sub(light, o); float tl = dot(L, d);          /* the lamp shows in reflections only */
    if (b && tl > 0 && (t < 0 || tl < t) && len(sub(add(o, mul(d, tl)), light)) < light_size) { V g = had(w, light_color); float k = fminf(1, 6/(fmaxf(g.x, fmaxf(g.y, g.z))+1e-6f)); if (b == 1 || w.x > .9f) sum = add(sum, mul(g, k*.6f)); return sum; }
    if (t < 0) return add(sum, had(w, sky(d)));
    V p = add(o, mul(d, t)), n = normal(p, 6e-4f*(1+t)); if (dot(n, d) > 0) n = mul(n, -1);
    Mat q = material(m, p, n); if (q.glow > 0) return add(sum, had(w, mul(q.color, q.glow)));
    V at = add(p, mul(n, 3e-3f*(1+t*.2f))); float c = fmaxf(0, -dot(n, d)), fr = powf(1-c, 5), f0 = q.metal > .5f ? 1 : fmaxf(q.coat, .25f)*(.04f+.96f*fr);
    if (rnd(s) < f0) { V r = sub(d, mul(n, 2*dot(d, n))); float a = q.metal > .5f ? q.rough : q.coat > 0 ? .04f+.15f*q.rough*(1-q.coat) : q.rough; float u = rnd(s), e = powf(u, 1/(2/(a*a*a*a+1e-4f)+1)); d = around(r, e, 6.2831853f*rnd(s)); if (dot(d, n) < 0) d = r; if (q.metal > .5f) w = had(w, q.color); o = at; continue; }
    V to = sub(add(light, mul(around(norm(sub(p, light)), 2*rnd(s)-1, 6.2831853f*rnd(s)), light_size)), at); float dist = len(to); to = mul(to, 1/dist); float nl = dot(n, to); int mm;
    w = had(w, q.color); if (nl > 0 && march(at, to, dist-light_size*.5f, &mm) < 0) sum = add(sum, mul(had(w, light_color), nl));
    d = around(n, sqrtf(rnd(s)), 6.2831853f*rnd(s)); o = at;
    if (b > 1) { float k = fmaxf(w.x, fmaxf(w.y, w.z)); if (rnd(s) > k) return sum; w = mul(w, 1/k); } }
  return sum; }
static void *work(void *u) { (void)u; V f = norm(sub(target, cam)), r = norm(cross(f, v(0,1,0))), up = cross(r, f); float k = tanf(fov*.00872665f), fd = focus > 0 ? focus : len(sub(target, cam));
  for (;;) { pthread_mutex_lock(&mu); int y = row++; pthread_mutex_unlock(&mu); if (y >= H) return 0;
    for (int x = 0; x < W; x++) { unsigned s = (y*W+x)*2654435761u + 7; V c = {0,0,0};
      for (int i = 0; i < N; i++) { float a = ((x+rnd(&s))/W*2-1)*k, b = (1-(y+rnd(&s))/H*2)*k*H/W, ph = 6.2831853f*rnd(&s), q = lens*sqrtf(rnd(&s));
        V d = add(add(f, mul(r, a)), mul(up, b)), e = add(mul(r, q*cosf(ph)), mul(up, q*sinf(ph))); V g = trace(add(cam, e), norm(sub(mul(d, fd), e)), &s); float l = fmaxf(g.x, fmaxf(g.y, g.z)); if (l > 8) g = mul(g, 8/l); c = add(c, g); }
      memcpy(img+(y*W+x)*3, &(V){c.x/N, c.y/N, c.z/N}, 12); } } }
static unsigned crc(unsigned c, const unsigned char *b, size_t n) { while (n--) { c ^= *b++; for (int k = 0; k < 8; k++) c = c&1 ? 0xedb88320u^(c>>1) : c>>1; } return c; }
static void be(unsigned char *p, unsigned x) { p[0] = x>>24; p[1] = x>>16; p[2] = x>>8; p[3] = x; }
static void chunk(FILE *f, const char *t, unsigned char *b, unsigned n) { unsigned char h[8], e[4]; be(h, n); memcpy(h+4, t, 4); fwrite(h, 1, 8, f); if (n) fwrite(b, 1, n, f); be(e, ~crc(crc(~0u, h+4, 4), b, n)); fwrite(e, 1, 4, f); }
int main(int argc, char **argv) { const char *out = argc > 1 ? argv[1] : "out.png"; W = argc > 2 ? atoi(argv[2]) : 480; H = argc > 3 ? atoi(argv[3]) : 300; N = argc > 4 ? atoi(argv[4]) : 24;
  light = v(-4, 6, 3); light_color = v(3, 2.9f, 2.7f); sky_top = v(.75f, .8f, .9f); sky_low = v(.55f, .52f, .5f); setup();
  img = malloc((size_t)W*H*12); int nt = (int)sysconf(_SC_NPROCESSORS_ONLN); if (nt > 2) nt--; if (nt > 64) nt = 64; pthread_t th[64]; for (int i = 0; i < nt; i++) pthread_create(th+i, 0, work, 0); for (int i = 0; i < nt; i++) pthread_join(th[i], 0);
  size_t line = W*3+1, raw = line*H, blocks = raw/65535+1; unsigned char *px = malloc(raw), *z = malloc(raw+blocks*5+6); 
  for (int y = 0; y < H; y++) { px[y*line] = 0; for (int x = 0; x < W*3; x++) { float c = img[y*W*3+x]*exposure; c = c*(2.51f*c*.6f+.03f)*.6f/((c*.6f)*(2.43f*c*.6f+.59f)+.14f); px[y*line+1+x] = 255*powf(cl(c, 0, 1), 1/2.2f)+.5f; } }
  size_t o = 0; z[o++] = 0x78; z[o++] = 1; unsigned a = 1, b = 0; for (size_t i = 0; i < raw; i += 65535) { unsigned n = raw-i < 65535 ? raw-i : 65535; z[o++] = i+n >= raw; z[o++] = n; z[o++] = n>>8; z[o++] = ~n; z[o++] = (~n)>>8; memcpy(z+o, px+i, n); o += n; }
  for (size_t i = 0; i < raw; i++) { a = (a+px[i])%65521; b = (b+a)%65521; } be(z+o, b<<16|a); o += 4;
  FILE *f = fopen(out, "wb"); if (!f) { perror(out); return 1; } fwrite("\x89PNG\r\n\x1a\n", 1, 8, f); unsigned char h[13]; be(h, W); be(h+4, H); h[8] = 8; h[9] = 2; h[10] = h[11] = h[12] = 0; chunk(f, "IHDR", h, 13); chunk(f, "IDAT", z, o); chunk(f, "IEND", 0, 0); return fclose(f); }
