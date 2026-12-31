// Discovery. No block assumptions for the BFS. Raw signed Lille input -> unordered binary states.
#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std;
using Word = uint32_t;
using Mask = __uint128_t;
using Term = array<Word,3>;
using State = array<Term,58>;
using Count = uint64_t;
static void require(bool ok){ if (!ok) throw runtime_error("graph invariant"); }
static int low(Mask s){ return uint64_t(s) ? countr_zero(uint64_t(s)) : 64+countr_zero(uint64_t(s>>64)); }
static Mask bit(int i){ return Mask(1)<<i; }
static State read_lille(const string &path){
    ifstream in(path); string s; getline(in,s); require(s=="brent-v1 3 5 5 58 Z");
    State st{};
    for(auto &t:st) for(int a=0;a<3;a++){
        if(a){char bar; require(bool(in>>bar) && bar=='|');}
        for(int i=0;i<(a==1?25:15);i++){
            int x; require(bool(in>>x) && -1<=x && x<=1);
            if(x) t[a]|=1u<<i;
        }
        require(t[a]);
    }
    require(!(in>>s)); return st;
}

struct Graph {
    vector<State> nodes;
    vector<int> depths;
    map<State,int> seen;
    Count moves=0;
    void insert(State &s,int d){
        sort(s.begin(),s.end());
        require(adjacent_find(s.begin(),s.end())==s.end());
        if(seen.emplace(s,int(nodes.size())).second){
            require(nodes.size()<20000); nodes.push_back(s); depths.push_back(d);
        }
    }
    void walk(State seed){
        insert(seed,0);
        for(size_t h=0;h<nodes.size();++h){
            const State u=nodes[h];
            for(int a=0;a<3;a++) for(int i=0;i<58;i++) for(int j=0;j<58;j++){
                if(i==j || u[i][a]!=u[j][a]) continue;
                const int b=(a+1)%3,c=(a+2)%3;
                State v=u; v[i][b]^=u[j][b]; v[j][c]^=u[i][c];
                require(v[i][b] && v[j][c]);
                ++moves; insert(v,depths[h]+1);
            }
        }
    }
};

// Increasing-index cliques of co-occurring terms. A clique is only a necessary condition.
// Count all prefixes through size six. A double-defect septuple has a deficient sextuple prefix.
struct Profile {
    ofstream gaps;
    Term pool[128]{};
    Mask adj[128]{};
    Word piv[3][25]{};
    int dim[3]{}, chosen[7]{};
    Count count[8]{}, defect[8]{}, twice[8]{};
    static int reduce(Word x,const Word *basis){
        while(x){int p=countr_zero(x); if(!basis[p]) break; x^=basis[p];}
        return int(x);
    }
    bool bounded(int i,int cap) const {
        for(int a:{1,0,2}) if(dim[a]>cap || (dim[a]==cap && reduce(pool[i][a],piv[a]))) return false;
        return true;
    }
    void next(int level,Mask left){
        count[level]++;
        int top=max({dim[0],dim[1],dim[2]});
        if(top<level) defect[level]++;
        if(top+2<=level) twice[level]++;
        while(left){
            int i=low(left); left&=left-1; chosen[level]=i;
            if(level==5){
                count[6]++;
                if(!bounded(i,5)) continue;
                defect[6]++;
                if(bounded(i,4)){
                    twice[6]++;
                    for(int h=0;h<6;h++) gaps<<chosen[h]<<(h==5?'\n':' ');
                }
            }
            int added[3];
            for(int a=0;a<3;a++){
                Word x=reduce(pool[i][a],piv[a]);
                added[a]=countr_zero(x);
                if(x){piv[a][added[a]]=x; ++dim[a];}
            }
            if(level<5) next(level+1,left&adj[i]);
            else for(Mask rest=left&adj[i];rest;rest&=rest-1){
                int j=low(rest); ++count[7];
                if(bounded(j,5)){
                    twice[7]++;
                    for(int h=0;h<6;h++) gaps<<chosen[h]<<' ';
                    gaps<<j<<'\n';
                }
            }
            for(int a=0;a<3;a++) if(added[a]<25){piv[a][added[a]]=0;--dim[a];}
        }
    }
    void run(const Graph &g,const string &dir){
        set<Term> all;
        for(const State &s:g.nodes) all.insert(s.begin(),s.end());
        require(all.size()<128); copy(all.begin(),all.end(),pool);
        ofstream states(dir+"/states.txt");
        for(size_t h=0;h<g.nodes.size();h++){
            Mask m=0;
            for(const Term &t:g.nodes[h]) m|=bit(int(lower_bound(pool,pool+all.size(),t)-pool));
            for(Mask bits=m;bits;bits&=bits-1) adj[low(bits)]|=m;
            states<<g.depths[h]<<' '<<uint64_t(m>>64)<<' '<<uint64_t(m)<<'\n';
        }
        ofstream out(dir+"/universe.txt");
        for(Term t:all) out<<t[0]<<' '<<t[1]<<' '<<t[2]<<'\n';
        gaps.open(dir+"/gaps.txt");
        next(0,bit(int(all.size()))-1);
        ofstream stats(dir+"/levels.txt");
        for(int k=0;k<=7;k++) stats<<k<<' '<<count[k]<<' '<<(k==7?-1:int64_t(defect[k]))<<' '<<twice[k]<<'\n';
        cout<<"graph "<<g.nodes.size()<<" states, "<<g.moves<<" directed flips, max distance "<<g.depths.back()<<", terms "<<all.size()<<"\n";
        cout<<"prefixes6 "<<count[6]<<", deficient 4/5/6 "<<defect[4]<<' '<<defect[5]<<' '<<defect[6]<<", double 5/6/7 "<<twice[5]<<' '<<twice[6]<<' '<<twice[7]<<'\n';
    }
};

// Search for a cross-block rank-one combination by row equality. Only one term per block.
struct Bridge {
    const State &s;
    int group[58]{},choice[5]{};
    ofstream out;
    Count hits=0;
    Bridge(const State &st,const string &dir):s(st),out(dir+"/bridges.txt"){
        for(int i=0;i<58;i++) group[i]=i;
        for(int i=0;i<58;i++) for(int j=0;j<i;j++) for(int a=0;a<3;a++) if(s[i][a]==s[j][a]){
            int x=group[i],y=group[j]; for(int &g:group) if(g==x) g=y;
        }
    }
    void test(int k,int a){
        int b=(a+1)%3,c=(a+2)%3;
        Word rows[25]{},x=0,y=0,active=0;
        for(int j=0;j<k;j++){
            const Term &t=s[choice[j]]; active|=t[b];
            for(Word r=t[b];r;r&=r-1) rows[countr_zero(r)]^=t[c];
        }
        for(;active;active&=active-1){
            int i=countr_zero(active);
            if(!rows[i]) continue;
            if(y && rows[i]!=y) return;
            y=rows[i]; x|=1u<<i;
        }
        require(x && y); ++hits;
        out<<a<<' '<<x<<' '<<y;
        for(int j=0;j<k;j++) out<<' '<<choice[j];
        out<<'\n';
    }
    void dfs(int k,int start,uint64_t used){
        if(k>=2) for(int a=0;a<3;a++) test(k,a);
        if(k==5) return;
        for(int i=start;i<58;i++){
            uint64_t b=uint64_t(1)<<group[i]; if(used&b) continue;
            choice[k]=i; dfs(k+1,i+1,used|b);
        }
    }
};
int main(int argc,char **argv){
    require(argc==3); State seed=read_lille(argv[1]); Graph g; g.walk(seed);
    Profile profile; profile.run(g,argv[2]);
    Bridge b(seed,argv[2]); b.dfs(0,0,0); cout<<"cross bridges "<<b.hits<<'\n';
}
