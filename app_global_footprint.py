import pandas as pd
import streamlit as st
import plotly.express as px

st.set_page_config(page_title='Mercer Global Curriculum Footprint', page_icon='🌍', layout='wide')

@st.cache_data
def load_data():
    df = pd.read_csv('global_curriculum_footprint_data.csv')
    for col in ['Is Travel Associated','Is MoM Associated','Is Study Abroad Associated']:
        if col in df.columns:
            df[col] = df[col].astype(str).str.lower().isin(['true','1','yes'])
    return df

df = load_data()

st.title('Mercer Global Curriculum Footprint')
st.caption('Explore what is taught, what is traveled, what is both taught and traveled, and who is doing the work.')

with st.sidebar:
    st.header('Filters')
    colleges = st.multiselect('School / College', sorted(df['College'].dropna().unique()))
    themes = st.multiselect('Global Learning Theme', sorted(df['Global Theme'].dropna().unique()))
    campuses = st.multiselect('Campus / Source Context', sorted(df['Campus'].dropna().unique()))
    mobility = st.multiselect('Mobility Host Category', sorted(df['Mobility Host Category'].dropna().unique()))
    travel_class = st.multiselect('Teaching / Travel Status', sorted(df['Travel Classification'].dropna().unique()))
    text = st.text_input('Search course, faculty/contact, program, or site')

f = df.copy()
if colleges:
    f = f[f['College'].isin(colleges)]
if themes:
    f = f[f['Global Theme'].isin(themes)]
if campuses:
    f = f[f['Campus'].isin(campuses)]
if mobility:
    f = f[f['Mobility Host Category'].isin(mobility)]
if travel_class:
    f = f[f['Travel Classification'].isin(travel_class)]
if text:
    blob = f.fillna('').astype(str).agg(' '.join, axis=1).str.lower()
    f = f[blob.str.contains(text.lower(), regex=False)]

c1,c2,c3,c4,c5 = st.columns(5)
c1.metric('Course rows', f.shape[0])
c2.metric('Unique course codes', f['Course Code'].nunique())
c3.metric('Colleges', f['College'].nunique())
c4.metric('Travel-associated rows', int(f['Is Travel Associated'].sum()))
c5.metric('Faculty/contact names', f['Who Is Doing The Work'].replace('', pd.NA).dropna().nunique())

st.divider()

left,right = st.columns(2)
with left:
    college = f.groupby('College', as_index=False).agg(
        global_courses=('Course Code','nunique'),
        travel_courses=('Is Travel Associated','sum'),
        mom_courses=('Is MoM Associated','sum'),
        study_abroad_courses=('Is Study Abroad Associated','sum')
    ).sort_values('global_courses', ascending=False)
    fig = px.bar(college, x='College', y=['global_courses','travel_courses','mom_courses','study_abroad_courses'], barmode='group', title='Global and Travel-Associated Courses by School/College')
    fig.update_layout(xaxis_tickangle=-35, legend_title_text='Measure')
    st.plotly_chart(fig, use_container_width=True)
with right:
    theme = f.groupby('Global Theme', as_index=False).agg(course_count=('Course Code','nunique')).sort_values('course_count', ascending=False)
    fig2 = px.bar(theme, x='course_count', y='Global Theme', orientation='h', title='Global Courses by Theme')
    fig2.update_layout(yaxis={'categoryorder':'total ascending'})
    st.plotly_chart(fig2, use_container_width=True)

left,right = st.columns(2)
with left:
    matrix = f.groupby(['Global Theme','College'], as_index=False).agg(course_count=('Course Code','nunique'))
    if not matrix.empty:
        fig3 = px.density_heatmap(matrix, x='College', y='Global Theme', z='course_count', histfunc='sum', title='Theme Footprint by School/College')
        fig3.update_layout(xaxis_tickangle=-35)
        st.plotly_chart(fig3, use_container_width=True)
with right:
    faculty = f[f['Who Is Doing The Work'].notna() & (f['Who Is Doing The Work']!='')].copy()
    faculty = faculty[~faculty['Who Is Doing The Work'].isin(['Not listed in source','Not listed in course description'])]
    faculty = faculty.groupby('Who Is Doing The Work', as_index=False).agg(course_rows=('Course Code','count'), travel_rows=('Is Travel Associated','sum')).sort_values('course_rows', ascending=False).head(20)
    fig4 = px.bar(faculty, x='course_rows', y='Who Is Doing The Work', orientation='h', title='Top Faculty/Contacts by Global Curriculum Rows')
    fig4.update_layout(yaxis={'categoryorder':'total ascending'})
    st.plotly_chart(fig4, use_container_width=True)

st.subheader('Master Course Footprint')
show_cols = ['Course Code','Course Title','College','Department','Campus','Global Theme','Travel Classification','Mobility Host Category','Travel Program(s)','Travel Site(s)','Who Is Doing The Work','Credits','Prerequisites','Catalog URL']
st.dataframe(f[show_cols], use_container_width=True, hide_index=True)

st.download_button('Download filtered data as CSV', data=f.to_csv(index=False), file_name='filtered_global_curriculum_footprint.csv', mime='text/csv')

st.info('Interpretation note: “Taught Only” means a course carries a global theme but does not match a CRM-confirmed travel course in the current source set. “Taught + Traveled” means the course appears in the confirmed travel course mapping.')
