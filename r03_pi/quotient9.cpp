// Codimension-one obstruction, discovery by rank-two decompositions; second pass is separate.
#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>
using namespace std;
using Mat=array<unsigned,7>;
struct Space {
    int d=0;unsigned piv[25]{};
    void put(unsigned x){
        while(x){int b=countr_zero(x);if(!piv[b]){piv[b]=x;d++;break;}x^=piv[b];}
    }
};
struct Slice {unsigned mask,u,v;};
static bool excluded(int a,const vector<array<unsigned,3>>&terms){
    int b=(a+1)%3,c=(a+2)%3;
    // All nonzero evaluations of A on its span. No basis shared with the checker.
    Space projections;
    for(int j=0;j<25;j++){
        unsigned h=0;for(int r=0;r<9;r++)h|=((terms[r][a]>>j)&1)<<r;
        projections.put(h);
    }
    if(projections.d!=7)return false;
    vector<unsigned> mids={0};
    for(unsigned h:projections.piv)if(h){int n=mids.size();for(int i=0;i<n;i++)mids.push_back(mids[i]^h);}
    Space inside;
    struct Patch {unsigned x,y,h;};
    vector<Patch> patches;
    for(unsigned h=1;h<128;h++){
        unsigned rows[25]{},u=0,v=0;
        for(unsigned m=mids[h];m;m&=m-1){
            auto t=terms[countr_zero(m)];for(unsigned r=t[b];r;r&=r-1)rows[countr_zero(r)]^=t[c];
        }
        bool big=false;
        for(unsigned r:rows)if(r && r!=u && r!=v && r!=(u^v)){
            if(!u)u=r;else if(!v)v=r;else {big=true;break;}
        }
        if(big)continue;
        if(!v){inside.put(h);continue;}
        // For each choice of the first right factor, the second can be either other line.
        for(unsigned y:{u,v,u^v})for(unsigned z:{u,v,u^v})if(y!=z){
            unsigned x=0;for(int j=0;j<25;j++)if(rows[j]==y || rows[j]==(y^z))x|=1u<<j;
            patches.push_back({x,y,h});
        }
    }
    if(inside.d==7)return false;
    sort(patches.begin(),patches.end(),[](auto p,auto q){return p.x<q.x || (p.x==q.x && p.y<q.y);});
    Space current=inside; unsigned x=0,y=0;
    for(auto r:patches){
        if(r.x!=x || r.y!=y){current=inside;x=r.x;y=r.y;}
        current.put(r.h);if(current.d==7)return false;
    }
    return true;
}
int main(){
    ifstream pool("universe.txt"),gaps("row.data"),certs("raw.data");ofstream out("cuts.data");
    vector<array<unsigned,3>> all;array<unsigned,3> t;while(pool>>t[0]>>t[1]>>t[2])all.push_back(t);
    if(all.size()!=100 || !gaps || !certs)return 1;
    string line;long long solved=0,miss=0;
    while(getline(certs,line)){
        vector<array<unsigned,3>> g;int pos;
        for(int j=0;j<9;j++){if(!(gaps>>pos))return 2;g.push_back(all.at(pos));}
        if(line!="?"){out<<line<<'\n';continue;}
        bool ok=false;
        for(int a=0;a<3;a++)if(excluded(a,g)){
            out<<"Q "<<a<<'\n';ok=true;solved++;break;
        }
        if(!ok){out<<"?\n";miss++;}
    }
    cout<<solved<<' '<<miss<<'\n';if(!out)return 3;
}
