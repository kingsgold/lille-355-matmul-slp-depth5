// Cold counter: no graph search, no scalar column bases. Enumerate on the local rank-one basis atlas.
// A row is a coordinate evaluated simultaneously at all possible term labels.
#include <array>
#include <bit>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std;
using Set=__uint128_t;
static Set singleton(int i){return Set(1)<<i;}
static int first(Set s){return uint64_t(s)==0?64+countr_zero(uint64_t(s>>64)):countr_zero(uint64_t(s));}
static int size_of(Set s){return popcount(uint64_t(s))+popcount(uint64_t(s>>64));}
static void check(bool p){if(!p)throw runtime_error("independent check failed");}
struct Space {
    Set row[25];
    int n=0;
    // Restrict the dual space to functionals vanishing on column i.
    int restrict_to(int i,Space &dest) const {
        Set pivot=0,bit=singleton(i); int count=0;
        for(int h=0;h<n;h++){
            Set r=row[h];
            if(r&bit){
                if(!pivot){pivot=r;continue;}
                r^=pivot;
            }
            dest.row[count++]=r;
        }
        dest.n=count;
        return pivot!=0;
    }
    Set in_span() const {
        Set out=0; for(int h=0;h<n;h++) out|=row[h]; return ~out;
    }
};
struct Dual {
    Space axis[3];
    int d[3]{};
    void choose(int i,Dual &next) const {
        for(int a=0;a<3;a++) next.d[a]=d[a]+axis[a].restrict_to(i,next.axis[a]);
    }
    Set keep(Set left,int cap) const {
        for(int a=0;a<3;a++){
            if(d[a]>cap) return 0;
            if(d[a]==cap) left&=axis[a].in_span();
        }
        return left;
    }
};
struct Counter {
    Set neighbors[127]{};
    int length=0;
    Dual path[7]{};
    int chosen[6]{};
    ofstream gaps;
    void emit(Set ids, int n){
        for(;ids;ids&=ids-1){
            for(int j=0;j<n;j++) gaps<<chosen[j]<<' ';
            gaps<<first(ids)<<'\n';
        }
    }
    long long nodes[8]{},loss[8]{},loss2[8]{};
    void read(const string &filename){
        ifstream in(filename); check(bool(in)); gaps.open(filename+".gaps");
        int id,valid; unsigned x,y,z;
        vector<pair<int,int>> info;
        while(in>>x>>y>>z>>id>>valid){
            check(length<127 && valid>0);
            for(int j=0;j<length;j++) if(info[j].first!=id || (info[j].second&valid)) neighbors[j]|=singleton(length);
            info.emplace_back(id,valid);
            int a=0;
            for(auto t:{x,y,z}){
                Space &p=path[0].axis[a++]; p.n=25;
                for(int j=0;j<25;j++) if((t>>j)&1) p.row[j]|=singleton(length);
            }
            ++length;
        }
        check(in.eof() && length>0);
    }
    void descend(int level,Set left){
        const Dual &u=path[level];
        nodes[level]++;
        bool ok1=true,ok2=true;
        for(auto d:u.d){ok1 &= d<level; ok2 &= d+2<=level;}
        loss[level]+=ok1; loss2[level]+=ok2;
        if(level==5){
            nodes[6]+=size_of(left);
            Set d2=u.keep(left,4); loss2[6]+=size_of(d2);emit(d2,5);
            Set bad=u.keep(left,5);
            loss[6]+=size_of(bad);
            for(;bad;bad&=bad-1){
                int i=first(bad);
                Set more=left&neighbors[i];
                nodes[7]+=size_of(more);
                u.choose(i,path[6]);
                Set d3=path[6].keep(more,5);loss2[7]+=size_of(d3);chosen[5]=i;emit(d3,6);
            }
            return;
        }
        for(;left;left&=left-1){
            int i=first(left);
            chosen[level]=i; u.choose(i,path[level+1]);
            descend(level+1,left&neighbors[i]);
        }
    }
    void profile(){
        descend(0,singleton(length)-1);
        for(int k=0;k<8;k++) cout<<k<<' '<<nodes[k]<<' '<<(k==7?-1:loss[k])<<' '<<loss2[k]<<'\n';
    }
};

// Row ranks of the matrix coordinates and the quadratic polynomials defining the Segre variety.
// Input consists only of block numbers and factor pairs. Compute minors directly by polarization.
struct Eliminate {
    vector<vector<uint64_t>> rows;
    int dim=0;
    explicit Eliminate(int m):rows(m){}
    void add(vector<uint64_t> &v){
        for(int i=0;i<int(v.size());i++){
            while(v[i]){
                auto &r=rows[64*i+countr_zero(v[i])];
                if(r.empty()){r=v;dim++;return;}
                for(int j=i;j<int(v.size());j++) v[j]^=r[j];
            }
        }
    }
};
static void segre(const string &filename){
    ifstream in(filename); int m,n; check(bool(in>>m>>n));
    int id; unsigned x,y;
    vector<int> block; vector<Set> entry(m*n);
    while(in>>id>>x>>y){
        int k=int(block.size()); check(k<127); block.push_back(id);
        for(int i=0;i<m;i++)for(int j=0;j<n;j++) if((x>>i)&(y>>j)&1u) entry[i*n+j]|=singleton(k);
    }
    check(in.eof()); int k=int(block.size());
    Eliminate mat(k);
    for(Set s:entry){vector<uint64_t> row={uint64_t(s),uint64_t(s>>64)};mat.add(row);}
    int internal=0,external=0;
    int pos[128][128]{};
    for(int i=0;i<k;i++)for(int j=0;j<i;j++) if(block[i]==block[j]) pos[j][i]=pos[i][j]=internal++;
    for(int i=0;i<k;i++)for(int j=0;j<i;j++) if(block[i]!=block[j]) pos[j][i]=pos[i][j]=internal+external++;
    Eliminate total(internal+external),diag(internal);
    for(int r=0;r<m;r++)for(int s=0;s<r;s++)for(int c=0;c<n;c++)for(int d=0;d<c;d++){
        vector<uint64_t> poly((internal+external+63)/64);
        for(auto [p,q]:{pair{r*n+c,s*n+d},pair{r*n+d,s*n+c}}){
            for(Set h=entry[p];h;h&=h-1) for(Set l=entry[q];l;l&=l-1){
                int i=first(h),j=first(l); if(i==j) continue;
                int z=pos[i][j]; poly[z/64]^=uint64_t(1)<<(z%64);
            }
        }
        vector<uint64_t> inpart(poly.begin(),poly.begin()+(internal+63)/64);
        if(internal%64) inpart.back()&=(uint64_t(1)<<(internal%64))-1;
        diag.add(inpart); total.add(poly);
    }
    cout<<k<<' '<<mat.dim<<' '<<diag.dim<<' '<<external<<' '<<total.dim-diag.dim<<'\n';
}
int main(int argc,char **argv){
    check(argc==3);
    if(string(argv[1])=="atlas"){Counter c;c.read(argv[2]);c.profile();}
    else {check(string(argv[1])=="segre");segre(argv[2]);}
}
