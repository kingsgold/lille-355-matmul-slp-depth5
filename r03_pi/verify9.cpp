// Cold certificate checker. Ranks use row XOR; codimension-one checks use left/right line bitmaps.
#include <array>
#include <bit>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <vector>
using namespace std;
using V=uint32_t;
using M=__uint128_t;
using Term=array<V,3>;
void demand(bool b){if(!b)throw runtime_error("invalid certificate");}
struct Family {
    V known[128]{};int size=1;
    int add(V x){
        int j=0;while(j<size && known[j]!=x)j++;
        if(j==size){demand(size<128);for(int t=0;t<size;t++)known[t+size]=known[t]^x;size*=2;}
        return j;
    }
};
using Matrix=array<V,7>;
struct Data {
    int d[3]{};Term rows[9];
    void setup(Term *subset){
        for(int i=0;i<3;i++){
            Family g;
            for(int j=0;j<9;j++)rows[j][i]=g.add(subset[j][i]);
            d[i]=countr_zero(unsigned(g.size));
        }
    }
    Matrix evaluate(unsigned mask,int a)const{
        Matrix z{};
        for(const auto &t:rows)if(popcount(t[a]&mask)%2){
            for(unsigned x=t[(a+2)%3];x;x&=x-1)z[countr_zero(x)]^=t[(a+1)%3];
        }
        return z;
    }
    static int reduce(Matrix z){
        int rank=0;
        for(int i=6;i>=0;i--){
            if(z[i]==0)continue;
            rank++;V b=z[i]&-z[i];for(int j=0;j<i;j++)if(z[j]&b)z[j]^=z[i];
        }
        return rank;
    }
    static int dim(M bits){
        V piv[7]{};int rank=0;
        for(;bits;bits&=bits-1){
            V x=uint64_t(bits)?countr_zero(uint64_t(bits)):64+countr_zero(uint64_t(bits>>64));
            while(x){int b=31-countl_zero(x);if(!piv[b]){piv[b]=x;rank++;break;}x^=piv[b];}
        }
        return rank;
    }
    bool quotient(int a)const{
        if(d[a]!=7)return false;
        M low=0;vector<pair<V,unsigned>> entries;
        for(unsigned h=1;h<128;h++){
            Matrix z=evaluate(h,a);int r=reduce(z);
            if(r<=1){low|=M(1)<<h;continue;}
            if(r>2)continue;
            // Project a possible exceptional summand into this rank-two matrix's row/column spans.
            // Conversely test every 3x3 pair of nonzero lines by actual addition, over F2.
            Family left,right;
            for(V row:z)right.add(row);
            for(int j=0;j<7;j++){
                V x=0;for(int i=0;i<7;i++)x|=((z[i]>>j)&1u)<<i;
                left.add(x);
            }
            demand(left.size==4 && right.size==4);
            for(int i=1;i<4;i++)for(int j=1;j<4;j++){
                Matrix w=z;V x=left.known[i],y=right.known[j];
                for(V u=x;u;u&=u-1)w[countr_zero(u)]^=y;
                if(reduce(w)==1)entries.emplace_back((x<<7)|y,h);
            }
        }
        if(dim(low)==7)return false;
        M by[16384]{};
        for(auto [label,h]:entries)by[label]|=M(1)<<h;
        for(auto [label,h]:entries)if(by[label]){
            if(dim(low|by[label])==7)return false;
            by[label]=0;
        }
        return true;
    }
    bool check_line(string line)const{
        istringstream in(line);char op;int a;
        if(!(in>>op>>a)||a<0||a>2)return false;
        if(op=='Q')return quotient(a);
        int lim=1<<d[a],h;
        if(op=='H'){
            if(!(in>>h)||h<=0||h>=lim)return false;
            for(int x=1;x<lim;x++)if(popcount(V(x&h))%2 && reduce(evaluate(x,a))<=9-d[a])return false;
            return true;
        }
        if(op!='F')return false;
        int total=0;M labels=1;
        while(in>>h){
            if(h<=0 || h>=lim || ((labels>>h)&1))return false;
            labels|=M(1)<<h;total+=reduce(evaluate(h,a));
        }
        int sz=popcount(uint64_t(labels))+popcount(uint64_t(labels>>64));
        return (1<<dim(labels))==sz && 2*total>8*sz;
    }
};
int main(){
    ifstream rows("column.data"),pool("universe.txt"),certs("cuts.data");ofstream residual("open.data");
    vector<Term> vals;Term t;
    while(pool>>t[0]>>t[1]>>t[2])vals.push_back(t);
    demand(vals.size()==100 && rows && certs);
    int n=0,h=0,f=0,q=0,u=0,rejected=0;string line;
    while(getline(certs,line)){
        Term sub[9];int prev=-1;
        for(auto &t:sub){int i;demand(bool(rows>>i) && i>prev);t=vals.at(i);prev=i;}
        if(line=="?"){residual<<n<<'\n';u++;}
        else {
            Data d;d.setup(sub);demand(d.check_line(line));
            if(rejected<6 && line[0]=='F'){
                string shortened=line.substr(0,line.find_last_of(' '));
                demand(!d.check_line(shortened));rejected++;
            }
            h+=line[0]=='H';f+=line[0]=='F';q+=line[0]=='Q';
        }
        n++;
    }
    int extra;demand(!(rows>>extra)&&rows.eof()&&n==h+f+q+u&&rejected==6);
    cout<<n<<' '<<h<<' '<<f<<' '<<q<<' '<<u<<' '<<rejected<<'\n';
}
