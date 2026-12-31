// Exact simultaneous double-defect enumeration by column echelon forms.
#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std;
using M=__uint128_t;
using U=uint32_t;
M bit(int i){return M(1)<<i;}
int low(M x){return uint64_t(x)?countr_zero(uint64_t(x)):64+countr_zero(uint64_t(x>>64));}
int pop(M x){return popcount(uint64_t(x))+popcount(uint64_t(x>>64));}
struct Search {
    int k,cap,n=0; unsigned long long count[14]{};
    U col[3][128]{}, piv[3][25]{};
    int rank[3]{}, chosen[14]{};
    M adj[128]{}; ofstream out;
    Search(int target,string path):k(target),cap(target-2),out(path){
        ifstream f("atlas.txt");unsigned x,y,z;int g,m;vector<pair<int,int>> a;
        while(f>>x>>y>>z>>g>>m){
            if(n>=127)throw runtime_error("too large");
            col[0][n]=x;col[1][n]=y;col[2][n]=z;
            for(int j=0;j<n;j++)if(g!=a[j].first||(m&a[j].second))adj[j]|=bit(n);
            a.emplace_back(g,m);n++;
        }
        if(!f.eof() || n!=100 || k<6 || k>11)throw runtime_error("input");
    }
    inline U reduce(int a,U x)const{
        while(x){U b=piv[a][31-countl_zero(x)];if(!b)break;x^=b;}
        return x;
    }
    // At depth cap, all remaining vectors in any saturated mode must lie in its current span.
    template<int a> M filter(M candidates)const{
        if(rank[a]!=cap)return candidates;
        M inside=0;
        while(candidates){int i=low(candidates);candidates&=candidates-1;
            if(!reduce(a,col[a][i]))inside|=bit(i);
        }
        return inside;
    }
    void enumerate(int d,M avail){
        ++count[d];
        if(d>=cap){avail=filter<1>(avail);if(!avail)return;avail=filter<0>(avail);if(!avail)return;avail=filter<2>(avail);}
        if(d==k-1){
            count[k]+=pop(avail);
            for(;avail;avail&=avail-1){for(int r=0;r<d;r++)out<<chosen[r]<<' ';out<<low(avail)<<'\n';}
            return;
        }
        for(;avail;avail&=avail-1){
            int i=low(avail);M left=avail&adj[i];
            if(pop(left)<k-d-1) continue;
            int p[3];
            for(int a=0;a<3;a++){
                U x=reduce(a,col[a][i]);p[a]=31-countl_zero(x);
                if(x){piv[a][p[a]]=x;rank[a]++;}
            }
            chosen[d]=i; enumerate(d+1,left);
            for(int a=0;a<3;a++)if(p[a]>=0){piv[a][p[a]]=0;rank[a]--;}
        }
    }
    void run(){
        enumerate(0,bit(n)-1);for(int j=0;j<=k;j++)cout<<count[j]<<(j==k?'\n':' ');
        if(!out)throw runtime_error("write");
    }
};
int main(int argc,char**argv){if(argc!=3)return 2;Search s(stoi(argv[1]),argv[2]);s.run();}
