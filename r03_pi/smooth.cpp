// Search: three gauges with entries in the divisors of D. All costs are gamma * D^3.
#include <algorithm>
#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <numeric>
#include <vector>
using namespace std;
using Gauge=array<int,5>;
static int a[58][3][5],b[58][5][5],w[58][3][5];
struct Each {
    vector<Gauge> points;
    int n,d;Gauge t{};
    void walk(int k,int g){
        if(k==n){if(g==1)points.push_back(t);return;}
        for(int i=1;i<=d;i++)if(d%i==0){t[k]=i;walk(k+1,gcd(i,g));}
    }
    Each(int len,int den):n(len),d(den){walk(0,0);}
};
int main(int argc,char**argv){
    if(argc!=2)return 1;
    int D=stoi(argv[1]);if(D!=2&&D!=6)return 2;
    ifstream f("lille.brent");string head;getline(f,head);
    if(head!="brent-v1 3 5 5 58 Z")return 3;
    for(int t=0;t<58;t++){
        for(auto &row:a[t])for(int &x:row){f>>x;x=abs(x);}
        char bar;f>>bar;if(bar!='|')return 4;
        for(auto &row:b[t])for(int &x:row){f>>x;x=abs(x);}
        f>>bar;if(bar!='|')return 4;
        for(auto &row:w[t])for(int &x:row){f>>x;x=abs(x);}
    }
    if(!f)return 4;
    auto rows=Each(3,D).points;auto large=Each(5,D).points;
    long long best=INT64_MAX,count=0,matches=0;Gauge X{},Y{},Z{};
    for(auto y:large){
        int A[58][3]{},B[58][5]{};
        for(int t=0;t<58;t++)for(int j=0;j<5;j++){
            for(int i=0;i<3;i++)A[t][i]+=a[t][i][j]*(D/y[j]);
            for(int k=0;k<5;k++)B[t][k]+=b[t][j][k]*y[j];
        }
        for(auto z:large){
            int K[3][5][3]{};
            for(int t=0;t<58;t++){
                int s=0;for(int k=0;k<5;k++)s+=B[t][k]*(D/z[k]);
                for(int i=0;i<3;i++)for(int j=0;j<5;j++)if(w[t][i][j]){
                    for(int l=0;l<3;l++)K[i][j][l]+=s*A[t][l];
                }
            }
            for(auto x:rows){
                ++count;long long worst=0;
                for(int i=0;i<3 && worst<=best;i++)for(int j=0;j<5;j++){
                    long long s=inner_product(K[i][j],K[i][j]+3,x.begin(),0LL);
                    worst=max(worst,s*z[j]*(D/x[i]));
                }
                if(worst<best){best=worst;matches=0;X=x;Y=y;Z=z;}
                if(worst==best)++matches;
            }
        }
    }
    cout<<rows.size()<<' '<<large.size()<<' '<<large.size()<<' '<<count<<' '<<best<<' '<<matches<<'\n';
    for(auto g:{X,Y,Z}){for(int x:g)if(x)cout<<x<<' ';cout<<'\n';}
}
