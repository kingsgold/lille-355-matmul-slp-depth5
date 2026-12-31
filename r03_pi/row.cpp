// Dual enumeration. Input: full list of state masks in catalog order, not block compatibility.
#include <array>
#include <bit>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
using namespace std;
using Set=__uint128_t;
Set tag(int k){return Set(1)<<k;}
int first(Set s){return uint64_t(s)?countr_zero(uint64_t(s)):64+countr_zero(uint64_t(s>>64));}
int size_of(Set s){return popcount(uint64_t(s>>64))+popcount(uint64_t(s));}
struct Projection {
    Set equations[25]; int used; int deficit;
    void add(int u,Projection& dest)const{
        Set b=tag(u);int i=0;
        while(i<used && !(equations[i]&b)){dest.equations[i]=equations[i];++i;}
        if(i==used){dest.used=used;dest.deficit=deficit+1;return;}
        Set p=equations[i];
        for(int j=i+1;j<used;++j){Set y=equations[j];dest.equations[j-1]=(y&b)?(y^p):y;}
        dest.used=used-1;dest.deficit=deficit;
    }
    Set forbidden()const{
        Set m=0; for(int s=0;s<used;s++)m|=equations[s]; return m;
    }
};
int main(int argc,char**argv){
    if(argc!=3)return 2;
    int k=stoi(argv[1]); if(k<6 || k>11)return 2;
    ifstream states("states.txt"),pool("universe.txt");ofstream ans(argv[2]);
    int depth,r=0;uint64_t top,bottom;Set links[100]{};
    while(states>>depth>>top>>bottom){
        Set s=(Set(top)<<64)|bottom;
        if(s>>100||size_of(s)!=58)return 3;
        for(;s;s&=s-1)links[first(s)]|=s&(s-1);
        r++;
    }
    if(!states.eof() || r!=5184)return 4;
    Projection basis[12][3]{}; int n=0;array<unsigned,3> t;
    while(pool>>t[0]>>t[1]>>t[2]){
        for(int s=0;s<3;s++){
            auto &p=basis[0][s];p.used=(s==1?25:15);
            for(int j=0;j<p.used;j++)if(t[s]&1u<<j)p.equations[j]|=tag(n);
        }
        if(++n>100)return 5;
    }
    if(n!=100||!pool.eof())return 6;
    uint64_t visited[12]{};Set tail[12]{};int ix[12]{};
    // Iterative stack. At depth d, to end with deficit >= 2, any mode
    // with deficit d+2-k must vanish on the next selected column modulo this prefix.
    int d=0;tail[0]=tag(n)-1;visited[0]=1;
    while(d>=0){
        if(!tail[d]){--d;continue;}
        int i=first(tail[d]);tail[d]&=tail[d]-1;
        Set next=tail[d]&links[i];
        if(size_of(next)<k-1-d)continue;
        ix[d]=i; visited[d+1]++;
        for(int h:{1,2,0}){
            auto &w=basis[d+1][h];basis[d][h].add(i,w);
            if(w.deficit==d+3-k)next&=~w.forbidden();
            if(!next) break;
        }
        if(d+2==k){
            while(next){
                ++visited[k];for(int h=0;h<=d;h++)ans<<ix[h]<<' ';
                ans<<first(next)<<'\n';next&=next-1;
            }
        }else if(next) tail[++d]=next;
    }
    if(!ans)return 7;
    for(int j=0;j<=k;j++)cout<<visited[j]<<(j==k?'\n':' ');
}
