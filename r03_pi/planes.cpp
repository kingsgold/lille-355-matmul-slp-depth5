// Complete binary rank test on the unclosed 6 x 6 x 6 patches. Coordinate column elimination.
#include <array>
#include <bit>
#include <cstdint>
#include <algorithm>
#include <fstream>
#include <iostream>
#include <map>
#include <vector>
#include <stdexcept>
using namespace std;
using W=uint64_t;
void require(bool ok){if(!ok)throw runtime_error("planes input or proof");}
struct Basis{
    W pivot[36]{};int d=0;
    void push(W x){
        while(x){int i=countr_zero(x);if(!pivot[i]){pivot[i]=x;d++;return;}x^=pivot[i];}
    }
    W rem(W x)const{for(int i=0;i<36;i++)if((x>>i)&1)x^=pivot[i];return x;}
};
W pairmat(int y,int z){W m=0;for(int j=0;j<6;j++)if(y>>j&1)m|=W(z)<<(6*j);return m;}
int main(int argc,char** argv){
    if(argc!=2)return 2;
    ifstream in(argv[1]);int count;require(bool(in>>count));
    for(int h=0;h<count;h++){
        int n;require(bool(in>>n));W mats[6]{};
        for(int i=0;i<n;i++){
            int x,y,z;require(bool(in>>x>>y>>z) && x>0 && x<64 && y>0 && y<64 && z>0 && z<64);
            for(int j=0;j<6;j++)if(x>>j&1)mats[j]^=pairmat(y,z);
        }
        Basis L;for(auto u:mats)L.push(u);require(L.d==6);
        map<W,vector<W>> buckets;
        for(int y=1;y<64;y++)for(int z=1;z<64;z++){W m=pairmat(y,z);buckets[L.rem(m)].push_back(m);}
        Basis inside;for(auto m:buckets[0])inside.push(m);
        buckets.erase(0);
        bool yes=inside.d==6;int top=inside.d;
        vector<W> keys;vector<vector<W>> entries;
        for(auto &[tag,v]:buckets){
            keys.push_back(tag);entries.push_back(v);
            Basis line=inside;for(W r:v)line.push(r);
            if(line.d==7)yes=true;
            top=max(top,line.d-1);
        }
        int k=int(keys.size());uint64_t pairs=0;
        for(int i=0;i<k;i++)for(int j=0;j<i;j++){
            ++pairs;
            W z=keys[i]^keys[j];const auto it=lower_bound(keys.begin(),keys.end(),z);
            int a=(it==keys.end() || *it!=z)?-1:int(it-keys.begin());
            if(inside.d+int(entries[i].size()+entries[j].size())+(a<0?0:int(entries[a].size()))<=top+2)continue;
            Basis U=inside;
            for(W x:entries[i])U.push(x);
            for(W x:entries[j])U.push(x);
            if(a>=0)for(W x:entries[a])U.push(x);
            if(U.d==8)yes=true;
            top=max(top,U.d-2);
        }
        cout<<inside.d<<' '<<k<<' '<<pairs<<' '<<top<<' '<<yes<<'\n';
    }
}
