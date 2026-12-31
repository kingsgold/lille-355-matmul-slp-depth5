// Independent inverse lookup: encode 15 scalar coordinates as a signed integer
// in base 256. Index the left sides, then probe from the one- and two-term RHS.
#include <array>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>
using Z=__int128;
using namespace std;
struct Mark {unsigned support; bool has_two; int pattern;};
int nt=0,longest=0,seen=0,kept=0,trivial=0,regular=0,neighbor=0,special=0;
Z col[59],base[62];
Z positive(Z x){return x<0?-x:x;}
void demand(bool b){if(!b)throw logic_error("radix mismatch");}
bool even_coords(Z x){
    for(int j=0;j<15;j++){
        if(x%2) return false;
        int rem=x%256;
        if(rem>127) rem-=256;
        if(rem< -128) rem+=256;
        x=(x-rem)/256;
    }
    return true;
}
void inspect(vector<int> items,int H,int start=0,int next=0){
    ++nt;
    const int n=int(items.size()),last=start?61:58;
    longest=max(longest,n);
    map<Z,vector<Mark>> forms;
    set<Z> distinct;
    vector<int> keys;
    for(int k=-15;k<=last;k++){
        if(!k) continue;
        Z x=k<0?(Z(1)<<(8*(-k-1))):base[k];
        if(x==0)continue;
        demand(distinct.insert(positive(x)).second);
        keys.push_back(k);
    }
    demand(distinct.size()==(start?64:61));
    int stop=1;
    for(int i=0;i<n;i++)stop*=5;
    const int values[5]={0,-2,1,-1,2};
    for(int word=stop-1;word>=0;--word){
        ++seen;
        int tmp=word,tag=0;
        unsigned mask=0;
        Z sum=0;
        bool odd=false,big=false;
        for(int j=0;j<n;++j){
            int a=values[tmp%5];
            tmp/=5;
            if(!a)continue;
            if(a%2) odd=true;
            else big=true;
            mask|=1u<<j;
            if(a>0)tag|=1<<j;
            sum+=a*base[items[j]];
        }
        if(!odd)continue;
        ++kept;
        demand(sum!=0);
        if(!big && __builtin_popcount(mask)<4) demand(!even_coords(sum));
        forms[positive(sum)].push_back({mask,big,tag});
    }
    auto get=[&](int id)->Z{
        if(id<0)return Z(1)<<(8*(-id-1));
        return base[id];
    };
    for(int x:keys)for(int y:keys)if(x<=y){
        for(int s:{-1,1}){
            Z rhs=positive(get(x)+s*get(y));
            if(!rhs)continue;
            auto it=forms.find(rhs);
            if(it==forms.end())continue;
            for(Mark m:it->second){
                if(m.has_two){
                    demand(x!=y);
                    continue;
                }
                set<int> active;
                for(int j=0;j<n;j++)if(m.support&(1u<<j))active.insert(items[j]);
                if(active.size()==2 && active.count(x) && active.count(y) && x!=y){
                    ++trivial;
                }else if(active.size()==1 && active.count(H)){
                    demand((H==26&&x==24&&y==37) ||
                           (H==24&&((x==19&&y==34)||(x==26&&y==37))));
                    ++regular;
                }else if(start && active==set<int>{59}){
                    demand((x==start&&y==23)||(x==next&&y==60));
                    ++neighbor;
                }else{
                    demand(!start && x==23 && y==23 && active==set<int>({1,3,4,5}));
                    // order of first table is H,6,5,4,3,2,1
                    demand(m.pattern==68||m.pattern==24);
                    ++special;
                }
            }
        }
    }
}
int main(int argc,char** argv){
  try{
    demand(argc==2);
    ifstream f(argv[1]);
    string header;
    getline(f,header);
    demand(header=="brent-v1 3 5 5 58 Z");
    int nz=0;
    for(int i=1;i<=58;i++){
        string token;
        for(int j=0;j<42;j++) demand(bool(f>>token));
        demand(token=="|");
        int weight=0;
        for(int j=0;j<15;j++){
            int a;
            demand(bool(f>>a)&&a>=-1&&a<=1);
            if(j==3){
                demand((i!=24&&i!=26)||a==0);
                demand((i!=19&&i!=34)||a!=0);
                nz+=abs(a);
            }
            weight+=abs(a);
            col[i]+=a*(Z(1)<<(8*j));
        }
        demand(weight>0);
        if(weight>1)base[i]=col[i];
    }
    string token;
    demand(nz==15&&!(f>>token));
    for(int h:{26,24})inspect({h,6,5,4,3,2,1},h);
    vector<int> steps={-4,5,-3,1};
    auto delta=[](int i){return i<0?-col[-i]:col[i];};
    demand(col[3]+col[4]-col[1]-col[5]==2*col[23]);
    for(int a:steps)for(int b:steps)if(b!=a)
    for(int c:steps)if(c!=a&&c!=b){
        int d=-1-a-b-c; // -4+5-3+1 = -1
        base[59]=col[23]+delta(a);
        base[60]=base[59]+delta(b);
        base[61]=-col[23]-delta(d);
        demand(base[61]==base[60]+delta(c));
        for(int h:{26,24})inspect({59,h,6,2},h,abs(a),abs(b));
    }
    cout<<"OK "<<nt<<' '<<longest<<' '<<seen<<' '<<kept<<' '<<trivial<<' '
        <<regular<<' '<<neighbor<<' '<<special<<'\n';
    return 0;
  }catch(const exception& e){cerr<<e.what()<<'\n';return 1;}
}
