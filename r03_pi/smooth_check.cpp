// Independent rectangular cost sweep: direct product norms, sparse output scatter, no pruning.
#include <vector>
#include <algorithm>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <numeric>
#include <string>
#include <sstream>
using namespace std;
using Combo=vector<long long>;
static vector<Combo> grid(int size,int D){
    vector<Combo> ret;
    vector<int> divisors=D==2?vector<int>{2,1}:vector<int>{6,3,2,1};
    int len=1;for(int i=0;i<size;i++)len*=int(divisors.size());
    for(int h=0;h<len;h++){
        int u=h;Combo x;bool odd=false,no3=false;
        for(int i=0;i<size;i++){
            int w=divisors[u%divisors.size()];u/=int(divisors.size());x.push_back(w);
            odd|=w%2!=0;no3|=w%3!=0;
        }
        if(odd&&no3)ret.push_back(x);
    }
    return ret;
}
int main(int argc,char **argv){
    if(argc!=2)return 1;
    int d=stoi(argv[1]);if(d!=2&&d!=6)return 2;
    auto i3=grid(3,d),i5=grid(5,d);
    vector<vector<int>> U,V,W(15);
    ifstream f("lille.brent");string line;getline(f,line);
    while(getline(f,line)){
        int index=int(U.size());replace(line.begin(),line.end(),'|',' ');istringstream in(line);
        U.emplace_back();V.emplace_back();
        for(int i=0;i<55;i++){
            int n;if(!(in>>n) || abs(n)>1)return 3;
            if(!n)continue;
            if(i<15)U.back().push_back(i);
            else if(i<40)V.back().push_back(i-15);
            else W[i-40].push_back(index);
        }
    }
    if(U.size()!=58)return 4;
    long long best=INT64_MAX,nleaf=0,match=0;
    vector<Combo> a(i3.size(),Combo(58)),b(i5.size(),Combo(58));
    for(const auto &y:i5){
        for(size_t t=0;t<58;t++){
            for(size_t r=0;r<i3.size();r++){
                long long w=0;for(int j:U[t])w+=d*i3[r][j/5]/y[j%5];a[r][t]=w;
            }
            for(size_t c=0;c<i5.size();c++){
                long long w=0;for(int j:V[t])w+=d*y[j/5]/i5[c][j%5];b[c][t]=w;
            }
        }
        for(size_t r=0;r<i3.size();r++)for(size_t c=0;c<i5.size();c++){
            long long score=0,prod[58];
            for(size_t t=0;t<58;t++)prod[t]=a[r][t]*b[c][t];
            for(int o=0;o<15;o++){
                long long val=0;for(int j:W[o])val+=prod[j];
                score=max(score,val*d*i5[c][o%5]/i3[r][o/5]);
            }
            if(score<best){best=score;match=0;}
            if(score==best)match++;
            nleaf++;
        }
    }
    cout<<i3.size()<<' '<<i5.size()<<' '<<i5.size()<<' '<<nleaf<<' '<<best<<' '<<match<<'\n';
}
