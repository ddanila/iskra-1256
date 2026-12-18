/* One retired instruction. Keep the pre-write RAM byte for masked stores. */
typedef struct {
  unsigned pc,a,w1,w2,page,addr,bank,sp,used,top,in,out,request,armed,size;
} boundary;

static boundary snapshot(const iskra_functional *m) {
  return (boundary){m->pc,m->acc,m->w1,m->w2,m->page,m->address,m->bank,m->sp,
    m->written,m->stack[m->sp],m->input,m->output,m->keys.request,m->keys.armed,m->ram_size};
}

static void dump_state(FILE *f,boundary b) {
  fprintf(f,"%x %x %x %x %x %x %x %x %x %x %x %x %x %x %x ",
    b.pc,b.a,b.w1,b.w2,b.page,b.addr,b.bank,b.sp,b.used,b.top,b.in,b.out,b.request,b.armed,b.size);
}

static void dump_sample(FILE *f,boundary b,const iskra_functional *m,unsigned result,unsigned old) {
  dump_state(f,b);
  dump_state(f,snapshot(m));
  fprintf(f,"%x %x",result,old);
  for(unsigned i=0;i<m->observe->count;i++) {
    iskra_access e=m->observe->access[i];
    fprintf(f," %x %x %x %x %x",e.kind,e.address,e.value,e.mask,e.present);
  }
  fputc('\n',f);
}

static unsigned old_byte(iskra_functional *m) {
  unsigned op=m->image[m->pc];
  if(op<0xd0 || op>=0xf0) return 0;
  unsigned a=24+(op&7);
  return m->ram[op&8 ? ((unsigned)m->page<<8)|m->ram[a] : a];
}
